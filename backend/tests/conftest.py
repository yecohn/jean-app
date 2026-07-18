from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        upload_dir=str(tmp_path / "uploads"),
        frontend_base_url="http://testserver",
    )
    with TestClient(app) as c:
        yield c


@pytest.fixture
def created_case(client):
    response = client.post(
        "/api/agent/cases",
        json={"client_name": "Ana Pérez", "phone": "+549111", "policy_number": "POL-1"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def answer_all_questions(client, token):
    case = client.get(f"/api/cases/token/{token}").json()
    values = {
        "incident_type": "Inundación",
        "incident_date": "2026-07-01",
        "location": "Calle Falsa 123",
        "description": "Se rompió una cañería e inundó la cocina.",
        "damaged_items": "Muebles de cocina y piso flotante.",
        "estimated_impact": "1000 EUR",
        "contact_name": "Ana Pérez",
        "contact_phone": "+549111",
    }
    for q in case["question_flow"]:
        r = client.put(f"/api/cases/token/{token}/answers/{q['id']}", json={"answer": values[q["id"]]})
        assert r.status_code == 200, r.text
    return client.get(f"/api/cases/token/{token}").json()
