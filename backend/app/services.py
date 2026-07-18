from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from sqlalchemy.orm import Session

from . import llm
from .interview import narrative_from_answers
from .models import Case, Proof, Verdict


def proof_path(upload_dir: str, case_id: int, stored_filename: str) -> Path:
    return Path(upload_dir) / f"case-{case_id}" / stored_filename


def verify_proof_for_case(db: Session, upload_dir: str, proof_id: int) -> None:
    proof = db.get(Proof, proof_id)
    if not proof:
        return
    case = proof.case
    narrative = narrative_from_answers(case.answers)
    result = llm.verify_proof(
        narrative,
        llm.ProofInput(
            path=str(proof_path(upload_dir, case.id, proof.stored_filename)),
            content_type=proof.content_type,
            filename=proof.original_filename,
        ),
    )
    proof.verdict = result.verdict
    proof.verdict_rationale = result.rationale
    db.commit()


def summary_payload(case: Case) -> dict:
    return {
        "reference": case.reference,
        "client": {
            "name": case.client.name,
            "phone": case.client.phone,
            "policy_number": case.client.policy_number,
        },
        "answers": [
            {"question_id": a.question_id, "label": a.label, "answer": a.answer}
            for a in case.answers
        ],
        "proofs": [
            {
                "filename": p.original_filename,
                "content_type": p.content_type,
                "verdict": p.verdict,
                "rationale": p.verdict_rationale,
            }
            for p in case.proofs
        ],
    }


def generate_summary_for_case(db: Session, case_id: int) -> None:
    case = db.get(Case, case_id)
    if not case:
        return
    result = llm.summarize_case(summary_payload(case))
    if any([result.incident_type, result.date, result.location, result.damage_description, result.evidence_assessment, result.follow_up_points]):
        case.summary_json = json.dumps(result.__dict__, ensure_ascii=False)
        db.commit()


def run_with_session(session_factory: Callable[[], Session], fn, *args) -> None:
    db = session_factory()
    try:
        fn(db, *args)
    finally:
        db.close()


def aggregate_verification_status(proofs: list[Proof]) -> str:
    if not proofs:
        return "sin_pruebas"
    verdicts = [p.verdict for p in proofs]
    if Verdict.contradicts.value in verdicts:
        return Verdict.contradicts.value
    if Verdict.unclear.value in verdicts:
        return Verdict.unclear.value
    if Verdict.pending.value in verdicts:
        return Verdict.pending.value
    return Verdict.supports.value
