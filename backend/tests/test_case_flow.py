from __future__ import annotations

import io
import zipfile

from app.llm import SummaryResult, VerdictResult
from app import services
from conftest import answer_all_questions


def test_walking_skeleton_case_creation_and_token_access(client, created_case):
    assert client.get("/health").json() == {"status": "ok"}
    token = created_case["token"]
    assert created_case["case"]["status"] == "draft"
    assert created_case["client_link"].endswith(f"/claim/{token}")

    ok = client.get(f"/api/cases/token/{token}")
    assert ok.status_code == 200
    assert ok.json()["client"]["name"] == "Ana Pérez"
    assert ok.json()["question_flow"]

    missing = client.get("/api/cases/token/no-such-token")
    assert missing.status_code == 404


def test_interview_answers_resume_submission_and_non_draft_rejection(client, created_case):
    token = created_case["token"]
    client.put(f"/api/cases/token/{token}/answers/incident_type", json={"answer": "Incendio"})
    resumed = client.get(f"/api/cases/token/{token}").json()
    assert resumed["answers"][0]["question_id"] == "incident_type"
    assert resumed["answers"][0]["answer"] == "Incendio"

    submitted = client.post(f"/api/cases/token/{token}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"
    assert submitted.json()["reference"].startswith("JEAN-")

    rejected = client.put(f"/api/cases/token/{token}/answers/location", json={"answer": "Otro lugar"})
    assert rejected.status_code == 409
    assert "No se pueden modificar" in rejected.json()["detail"]


def test_proof_upload_validation_file_retrieval_delete_and_non_draft_rejection(client, created_case, monkeypatch):
    monkeypatch.setattr(services.llm, "verify_proof", lambda narrative, proof: VerdictResult("supports", "La foto coincide con el relato."))
    token = created_case["token"]
    answer_all_questions(client, token)

    uploaded = client.post(
        f"/api/cases/token/{token}/proofs",
        files={"file": ("cocina.jpg", b"fake-image", "image/jpeg")},
    )
    assert uploaded.status_code == 200, uploaded.text
    proof = client.get(f"/api/cases/token/{token}").json()["proofs"][0]
    assert proof["verdict"] == "supports"
    assert proof["verdict_rationale"] == "La foto coincide con el relato."

    file_resp = client.get(proof["file_url"])
    assert file_resp.status_code == 200
    assert file_resp.content == b"fake-image"

    bad_type = client.post(
        f"/api/cases/token/{token}/proofs",
        files={"file": ("mal.txt", b"x", "text/plain")},
    )
    assert bad_type.status_code == 400
    assert "Tipo de archivo no permitido" in bad_type.json()["detail"]

    deleted = client.delete(f"/api/cases/token/{token}/proofs/{proof['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["proofs"] == []

    client.post(f"/api/cases/token/{token}/submit")
    late_upload = client.post(
        f"/api/cases/token/{token}/proofs",
        files={"file": ("otra.jpg", b"x", "image/jpeg")},
    )
    assert late_upload.status_code == 409
    assert "antes de enviar" in late_upload.json()["detail"]


def test_oversized_upload_rejected_in_spanish(client, created_case):
    client.app.state.max_upload_bytes = 3
    token = created_case["token"]
    resp = client.post(
        f"/api/cases/token/{token}/proofs",
        files={"file": ("grande.png", b"1234", "image/png")},
    )
    assert resp.status_code == 413
    assert "tamaño máximo" in resp.json()["detail"]


def test_upload_schedules_background_verification_without_calling_llm_inline(client, created_case, monkeypatch):
    from starlette.background import BackgroundTasks

    scheduled = []
    monkeypatch.setattr(BackgroundTasks, "add_task", lambda self, fn, *args, **kwargs: scheduled.append((fn, args, kwargs)))
    monkeypatch.setattr(services.llm, "verify_proof", lambda narrative, proof: (_ for _ in ()).throw(AssertionError("LLM called inline")))

    token = created_case["token"]
    response = client.post(f"/api/cases/token/{token}/proofs", files={"file": ("foto.jpg", b"img", "image/jpeg")})

    assert response.status_code == 200
    assert scheduled, "verification should be scheduled as a background task"
    assert response.json()["proofs"][0]["verdict"] == "pending"


def test_background_verification_pending_on_llm_failure_and_submission_still_succeeds(client, created_case, monkeypatch):
    monkeypatch.setattr(services.llm, "verify_proof", lambda narrative, proof: VerdictResult("pending", "Pendiente de verificación automática."))
    token = created_case["token"]
    answer_all_questions(client, token)
    upload = client.post(f"/api/cases/token/{token}/proofs", files={"file": ("doc.pdf", b"texto", "application/pdf")})
    assert upload.status_code == 200
    submitted = client.post(f"/api/cases/token/{token}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"
    after = client.get(f"/api/cases/token/{token}").json()
    assert after["proofs"][0]["verdict"] == "pending"


def test_summary_generation_on_submit_failure_and_regeneration(client, created_case, monkeypatch):
    token = created_case["token"]
    answer_all_questions(client, token)
    monkeypatch.setattr(services.llm, "summarize_case", lambda payload: SummaryResult("", "", "", "", "", []))
    submitted = client.post(f"/api/cases/token/{token}/submit")
    assert submitted.status_code == 200
    case_id = submitted.json()["id"]
    assert client.get(f"/api/agent/cases/{case_id}").json()["summary"] is None

    monkeypatch.setattr(
        services.llm,
        "summarize_case",
        lambda payload: SummaryResult(
            "Inundación",
            "2026-07-01",
            "Calle Falsa 123",
            "Daños en muebles y piso.",
            "Las pruebas pendientes requieren revisión.",
            ["Solicitar factura de reparación"],
        ),
    )
    regenerated = client.post(f"/api/agent/cases/{case_id}/summary/regenerate")
    assert regenerated.status_code == 200
    summary = regenerated.json()["summary"]
    assert summary["incident_type"] == "Inundación"
    assert "Solicitar factura" in summary["follow_up_points"][0]


def test_agent_case_list_filter_sort_status_transitions_and_export(client, monkeypatch):
    monkeypatch.setattr(
        services.llm,
        "summarize_case",
        lambda payload: SummaryResult("Inundación", "2026-07-01", "Calle Falsa", "Daños", "Correcto", []),
    )
    first = client.post("/api/agent/cases", json={"client_name": "Uno", "phone": "1", "policy_number": "P1"}).json()
    second = client.post("/api/agent/cases", json={"client_name": "Dos", "phone": "2", "policy_number": "P2"}).json()
    answer_all_questions(client, first["token"])
    client.post(f"/api/cases/token/{first['token']}/proofs", files={"file": ("a.png", b"img", "image/png")})
    submitted = client.post(f"/api/cases/token/{first['token']}/submit").json()

    listed = client.get("/api/agent/cases?status=submitted&sort=asc")
    assert listed.status_code == 200
    assert [c["reference"] for c in listed.json()["cases"]] == [submitted["reference"]]
    assert listed.json()["cases"][0]["incident_type"] == "Inundación"

    desc = client.get("/api/agent/cases?sort=desc").json()["cases"]
    assert desc[0]["reference"] == second["case"]["reference"]

    detail = client.get(f"/api/agent/cases/{submitted['id']}")
    assert detail.status_code == 200
    assert detail.json()["answers"]
    assert detail.json()["proofs"]

    invalid = client.patch(f"/api/agent/cases/{submitted['id']}/status", json={"status": "sent"})
    assert invalid.status_code == 409
    in_review = client.patch(f"/api/agent/cases/{submitted['id']}/status", json={"status": "in_review"})
    assert in_review.status_code == 200
    sent = client.patch(f"/api/agent/cases/{submitted['id']}/status", json={"status": "sent"})
    assert sent.status_code == 200
    closed = client.patch(f"/api/agent/cases/{submitted['id']}/status", json={"status": "closed"})
    assert closed.status_code == 200

    export = client.get(f"/api/agent/cases/{submitted['id']}/export")
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("application/zip")
    assert submitted["reference"] in export.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(export.content)) as zf:
        names = zf.namelist()
        assert "resumen.txt" in names
        assert "pruebas/a.png" in names
        text = zf.read("resumen.txt").decode("utf-8")
        assert "Carpeta de siniestro" in text
        assert "Entrevista" in text
        assert "Pruebas" in text
