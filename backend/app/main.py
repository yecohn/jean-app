from __future__ import annotations

import io
import json
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from .config import get_settings
from .database import Base, make_engine
from .interview import QUESTION_BY_ID, QUESTION_FLOW
from .models import Case, CaseStatus, Client, InterviewAnswer, Proof, utcnow
from .schemas import AnswerUpsert, CaseCreateOut, CaseOut, ClientCreate, StatusUpdate
from .services import (
    aggregate_verification_status,
    generate_summary_for_case,
    proof_path,
    run_with_session,
    verify_proof_for_case,
)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "application/pdf"}
VALID_AGENT_TRANSITIONS = {
    CaseStatus.submitted.value: CaseStatus.in_review.value,
    CaseStatus.in_review.value: CaseStatus.sent.value,
    CaseStatus.sent.value: CaseStatus.closed.value,
}


def create_app(database_url: str | None = None, upload_dir: str | None = None, frontend_base_url: str | None = None) -> FastAPI:
    settings = get_settings()
    db_url = database_url or settings.database_url
    uploads = upload_dir or settings.upload_dir
    frontend = (frontend_base_url or settings.frontend_base_url).rstrip("/")
    Path(uploads).mkdir(parents=True, exist_ok=True)

    engine = make_engine(db_url)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    app = FastAPI(title="jean-app")
    app.state.SessionLocal = SessionLocal
    app.state.upload_dir = uploads
    app.state.frontend_base_url = frontend
    app.state.max_upload_bytes = settings.max_upload_bytes

    # MVP/dev mode: allow browser calls from any frontend host/port.
    # This effectively disables CORS restrictions for local/demo use.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def get_case_by_token_or_404(db: Session, token: str) -> Case:
        case = db.execute(
            select(Case)
            .where(Case.token == token)
            .options(joinedload(Case.client), joinedload(Case.answers), joinedload(Case.proofs))
        ).unique().scalar_one_or_none()
        if not case:
            raise HTTPException(status_code=404, detail="Caso no encontrado")
        return case

    def get_case_by_id_or_404(db: Session, case_id: int) -> Case:
        case = db.execute(
            select(Case)
            .where(Case.id == case_id)
            .options(joinedload(Case.client), joinedload(Case.answers), joinedload(Case.proofs))
        ).unique().scalar_one_or_none()
        if not case:
            raise HTTPException(status_code=404, detail="Caso no encontrado")
        return case

    def parse_summary(raw: str | None) -> dict[str, Any] | None:
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def iso(dt) -> str | None:
        return dt.isoformat() if dt else None

    def serialize_case(case: Case, include_questions: bool = False) -> dict[str, Any]:
        return {
            "id": case.id,
            "reference": case.reference,
            "token": case.token,
            "status": case.status,
            "client": {
                "id": case.client.id,
                "name": case.client.name,
                "phone": case.client.phone,
                "policy_number": case.client.policy_number,
            },
            "answers": [
                {"question_id": a.question_id, "label": a.label, "answer": a.answer, "position": a.position}
                for a in sorted(case.answers, key=lambda a: a.position)
            ],
            "proofs": [
                {
                    "id": p.id,
                    "original_filename": p.original_filename,
                    "content_type": p.content_type,
                    "size_bytes": p.size_bytes,
                    "verdict": p.verdict,
                    "verdict_rationale": p.verdict_rationale,
                    "file_url": f"/api/cases/token/{case.token}/proofs/{p.id}/file",
                }
                for p in case.proofs
            ],
            "summary": parse_summary(case.summary_json),
            "submitted_at": iso(case.submitted_at),
            "created_at": iso(case.created_at),
            "updated_at": iso(case.updated_at),
            "question_flow": QUESTION_FLOW if include_questions else None,
        }

    def client_link(token: str) -> str:
        return f"{frontend}/claim/{token}"

    def schedule_verification(background_tasks: BackgroundTasks, proof_id: int) -> None:
        background_tasks.add_task(run_with_session, SessionLocal, verify_proof_for_case, uploads, proof_id)

    def schedule_summary(background_tasks: BackgroundTasks, case_id: int) -> None:
        background_tasks.add_task(run_with_session, SessionLocal, generate_summary_for_case, case_id)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/interview/questions")
    def questions():
        return {"questions": QUESTION_FLOW}

    @app.post("/api/agent/cases", response_model=CaseCreateOut)
    def create_case(payload: ClientCreate, db: Session = Depends(get_db)):
        client = Client(name=payload.client_name.strip(), phone=payload.phone.strip(), policy_number=payload.policy_number.strip())
        case = Case(reference="PENDING", token=uuid.uuid4().hex, status=CaseStatus.draft.value, client=client)
        db.add(case)
        db.flush()
        case.reference = f"JEAN-{case.id:06d}"
        db.commit()
        db.refresh(case)
        return {"token": case.token, "client_link": client_link(case.token), "case": serialize_case(case, include_questions=True)}

    @app.get("/api/cases/token/{token}", response_model=CaseOut)
    def case_by_token(token: str, db: Session = Depends(get_db)):
        return serialize_case(get_case_by_token_or_404(db, token), include_questions=True)

    @app.put("/api/cases/token/{token}/answers/{question_id}", response_model=CaseOut)
    def upsert_answer(token: str, question_id: str, payload: AnswerUpsert, db: Session = Depends(get_db)):
        case = get_case_by_token_or_404(db, token)
        if case.status != CaseStatus.draft.value:
            raise HTTPException(status_code=409, detail="No se pueden modificar respuestas de un caso ya enviado")
        question = QUESTION_BY_ID.get(question_id)
        if not question:
            raise HTTPException(status_code=404, detail="Pregunta no encontrada")
        existing = next((a for a in case.answers if a.question_id == question_id), None)
        if existing:
            existing.answer = payload.answer.strip()
            existing.updated_at = utcnow()
        else:
            db.add(
                InterviewAnswer(
                    case_id=case.id,
                    question_id=question_id,
                    label=question["label"],
                    answer=payload.answer.strip(),
                    position=question["position"],
                )
            )
        db.commit()
        return serialize_case(get_case_by_token_or_404(db, token), include_questions=True)

    @app.post("/api/cases/token/{token}/proofs", response_model=CaseOut)
    async def upload_proof(
        token: str,
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
    ):
        case = get_case_by_token_or_404(db, token)
        if case.status != CaseStatus.draft.value:
            raise HTTPException(status_code=409, detail="Solo se pueden subir pruebas antes de enviar el caso")
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(status_code=400, detail="Tipo de archivo no permitido. Usa JPG, PNG o PDF.")
        raw = await file.read()
        if len(raw) > app.state.max_upload_bytes:
            raise HTTPException(status_code=413, detail="El archivo supera el tamaño máximo permitido")
        case_dir = Path(uploads) / f"case-{case.id}"
        case_dir.mkdir(parents=True, exist_ok=True)
        suffix = Path(file.filename or "prueba").suffix.lower()
        stored = f"{uuid.uuid4().hex}{suffix}"
        (case_dir / stored).write_bytes(raw)
        proof = Proof(
            case_id=case.id,
            original_filename=file.filename or "prueba",
            stored_filename=stored,
            content_type=file.content_type or "application/octet-stream",
            size_bytes=len(raw),
        )
        db.add(proof)
        db.commit()
        db.refresh(proof)
        schedule_verification(background_tasks, proof.id)
        return serialize_case(get_case_by_token_or_404(db, token), include_questions=True)

    @app.delete("/api/cases/token/{token}/proofs/{proof_id}", response_model=CaseOut)
    def delete_proof(token: str, proof_id: int, db: Session = Depends(get_db)):
        case = get_case_by_token_or_404(db, token)
        if case.status != CaseStatus.draft.value:
            raise HTTPException(status_code=409, detail="No se pueden eliminar pruebas de un caso ya enviado")
        proof = next((p for p in case.proofs if p.id == proof_id), None)
        if not proof:
            raise HTTPException(status_code=404, detail="Prueba no encontrada")
        path = proof_path(uploads, case.id, proof.stored_filename)
        if path.exists():
            path.unlink()
        db.delete(proof)
        db.commit()
        return serialize_case(get_case_by_token_or_404(db, token), include_questions=True)

    @app.get("/api/cases/token/{token}/proofs/{proof_id}/file")
    def proof_file(token: str, proof_id: int, db: Session = Depends(get_db)):
        case = get_case_by_token_or_404(db, token)
        proof = next((p for p in case.proofs if p.id == proof_id), None)
        if not proof:
            raise HTTPException(status_code=404, detail="Prueba no encontrada")
        path = proof_path(uploads, case.id, proof.stored_filename)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Archivo no encontrado")
        return FileResponse(path, media_type=proof.content_type, filename=proof.original_filename)

    @app.post("/api/cases/token/{token}/submit", response_model=CaseOut)
    def submit_case(token: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
        case = get_case_by_token_or_404(db, token)
        if case.status != CaseStatus.draft.value:
            return serialize_case(case, include_questions=True)
        case.status = CaseStatus.submitted.value
        case.submitted_at = datetime.now(timezone.utc)
        db.commit()
        for proof in case.proofs:
            if proof.verdict == "pending":
                schedule_verification(background_tasks, proof.id)
        schedule_summary(background_tasks, case.id)
        return serialize_case(get_case_by_token_or_404(db, token), include_questions=True)

    @app.get("/api/agent/cases")
    def list_cases(
        status: str | None = Query(default=None),
        sort: str = Query(default="desc", pattern="^(asc|desc)$"),
        db: Session = Depends(get_db),
    ):
        stmt = select(Case).options(joinedload(Case.client), joinedload(Case.answers), joinedload(Case.proofs))
        if status:
            stmt = stmt.where(Case.status == status)
        stmt = stmt.order_by(asc(Case.created_at) if sort == "asc" else desc(Case.created_at))
        cases = db.execute(stmt).unique().scalars().all()
        items = []
        for case in cases:
            answers = {a.question_id: a.answer for a in case.answers}
            items.append(
                {
                    "id": case.id,
                    "reference": case.reference,
                    "client_name": case.client.name,
                    "incident_type": answers.get("incident_type"),
                    "submitted_at": iso(case.submitted_at),
                    "created_at": iso(case.created_at),
                    "verification_status": aggregate_verification_status(case.proofs),
                    "status": case.status,
                    "client_link": client_link(case.token),
                }
            )
        return {"cases": items}

    @app.get("/api/agent/cases/{case_id}", response_model=CaseOut)
    def agent_case_detail(case_id: int, db: Session = Depends(get_db)):
        return serialize_case(get_case_by_id_or_404(db, case_id), include_questions=False)

    @app.patch("/api/agent/cases/{case_id}/status", response_model=CaseOut)
    def update_status(case_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
        case = get_case_by_id_or_404(db, case_id)
        expected = VALID_AGENT_TRANSITIONS.get(case.status)
        if payload.status != expected:
            raise HTTPException(status_code=409, detail="Transición de estado inválida")
        case.status = payload.status
        db.commit()
        return serialize_case(get_case_by_id_or_404(db, case_id), include_questions=False)

    @app.post("/api/agent/cases/{case_id}/summary/regenerate", response_model=CaseOut)
    def regenerate_summary(case_id: int, db: Session = Depends(get_db)):
        get_case_by_id_or_404(db, case_id)
        generate_summary_for_case(db, case_id)
        return serialize_case(get_case_by_id_or_404(db, case_id), include_questions=False)

    @app.get("/api/agent/cases/{case_id}/export")
    def export_case(case_id: int, db: Session = Depends(get_db)):
        case = get_case_by_id_or_404(db, case_id)
        buf = io.BytesIO()
        summary = parse_summary(case.summary_json) or {}
        lines = [
            f"Carpeta de siniestro {case.reference}",
            "",
            f"Cliente: {case.client.name}",
            f"Teléfono: {case.client.phone}",
            f"Póliza: {case.client.policy_number}",
            f"Estado: {case.status}",
            "",
            "Resumen",
            f"Tipo: {summary.get('incident_type', '')}",
            f"Fecha: {summary.get('date', '')}",
            f"Lugar: {summary.get('location', '')}",
            f"Daños: {summary.get('damage_description', '')}",
            f"Evaluación de pruebas: {summary.get('evidence_assessment', '')}",
            "Pendientes / alertas: " + "; ".join(summary.get("follow_up_points", []) or []),
            "",
            "Entrevista",
        ]
        for a in sorted(case.answers, key=lambda x: x.position):
            lines.append(f"- {a.label}: {a.answer}")
        lines.extend(["", "Pruebas"])
        for p in case.proofs:
            lines.append(f"- {p.original_filename}: {p.verdict} — {p.verdict_rationale}")
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("resumen.txt", "\n".join(lines))
            for p in case.proofs:
                path = proof_path(uploads, case.id, p.stored_filename)
                if path.exists():
                    zf.write(path, f"pruebas/{p.original_filename}")
        buf.seek(0)
        headers = {"Content-Disposition": f'attachment; filename="{case.reference}.zip"'}
        return StreamingResponse(buf, media_type="application/zip", headers=headers)

    return app


app = create_app()
