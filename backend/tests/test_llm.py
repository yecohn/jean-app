from __future__ import annotations

import json

import pytest
import respx
from httpx import Response

from app.llm import ProofInput, summarize_case, verify_proof


@pytest.fixture(autouse=True)
def llm_env(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://llm.example/v1")
    monkeypatch.setenv("LLM_MODEL", "vision-model")
    monkeypatch.setenv("LLM_API_KEY", "secret")


def chat_response(content: dict):
    return {"choices": [{"message": {"content": json.dumps(content, ensure_ascii=False)}}]}


@respx.mock
def test_verify_proof_prompt_assembly_image_json_parsing_and_verdict_mapping(tmp_path):
    proof_file = tmp_path / "foto.jpg"
    proof_file.write_bytes(b"image-bytes")
    seen = {}

    def handler(request):
        seen["authorization"] = request.headers["authorization"]
        payload = json.loads(request.content)
        seen["payload"] = payload
        return Response(200, json=chat_response({"verdict": "supports", "rationale": "La imagen muestra una cocina inundada."}))

    respx.post("https://llm.example/v1/chat/completions").mock(side_effect=handler)
    result = verify_proof("Relato de inundación", ProofInput(str(proof_file), "image/jpeg", "foto.jpg"))

    assert result.verdict == "supports"
    assert result.rationale.startswith("La imagen")
    assert seen["authorization"] == "Bearer secret"
    assert seen["payload"]["model"] == "vision-model"
    user_content = seen["payload"]["messages"][1]["content"]
    assert "Relato de inundación" in user_content[0]["text"]
    assert user_content[2]["image_url"]["url"].startswith("data:image/jpeg;base64,")


@respx.mock
def test_verify_proof_pdf_text_and_invalid_verdict_returns_pending(tmp_path):
    proof_file = tmp_path / "doc.pdf"
    proof_file.write_bytes("Factura de reparación".encode())
    seen = {}

    def handler(request):
        seen["payload"] = json.loads(request.content)
        return Response(200, json=chat_response({"verdict": "other", "rationale": "no"}))

    respx.post("https://llm.example/v1/chat/completions").mock(side_effect=handler)
    result = verify_proof("Daños", ProofInput(str(proof_file), "application/pdf", "doc.pdf"))

    assert result.verdict == "pending"
    assert "Texto extraído" in seen["payload"]["messages"][1]["content"][1]["text"]


@respx.mock
def test_summarize_case_structured_summary_in_spanish():
    respx.post("https://llm.example/v1/chat/completions").respond(
        200,
        json=chat_response(
            {
                "incident_type": "Incendio",
                "date": "2026-07-02",
                "location": "Madrid",
                "damage_description": "Daños por humo.",
                "evidence_assessment": "Fotos coherentes.",
                "follow_up_points": ["Pedir presupuesto"],
            }
        ),
    )
    result = summarize_case({"answers": [{"label": "Descripción", "answer": "Hubo fuego"}]})
    assert result.incident_type == "Incendio"
    assert result.follow_up_points == ["Pedir presupuesto"]


@pytest.mark.parametrize("status", [500, 429])
@respx.mock
def test_http_failures_return_pending_or_empty_summary(tmp_path, status):
    proof_file = tmp_path / "foto.png"
    proof_file.write_bytes(b"x")
    respx.post("https://llm.example/v1/chat/completions").respond(status)
    assert verify_proof("narrativa", ProofInput(str(proof_file), "image/png", "foto.png")).verdict == "pending"
    assert summarize_case({"answers": []}).incident_type == ""


@respx.mock
def test_malformed_json_returns_pending_or_empty_summary(tmp_path):
    proof_file = tmp_path / "foto.png"
    proof_file.write_bytes(b"x")
    respx.post("https://llm.example/v1/chat/completions").respond(200, json={"choices": [{"message": {"content": "no-json"}}]})
    assert verify_proof("narrativa", ProofInput(str(proof_file), "image/png", "foto.png")).verdict == "pending"
    assert summarize_case({"answers": []}).incident_type == ""
