from __future__ import annotations

import base64
import json
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

VALID_VERDICTS = {"supports", "unclear", "contradicts"}


@dataclass(frozen=True)
class ProofInput:
    path: str
    content_type: str
    filename: str


@dataclass(frozen=True)
class VerdictResult:
    verdict: str
    rationale: str


@dataclass(frozen=True)
class SummaryResult:
    incident_type: str
    date: str
    location: str
    damage_description: str
    evidence_assessment: str
    follow_up_points: list[str]


def pending_verdict() -> VerdictResult:
    return VerdictResult("pending", "Pendiente de verificación automática.")


def empty_summary() -> SummaryResult:
    return SummaryResult("", "", "", "", "", [])


def _settings() -> tuple[str, str, str, float]:
    return (
        os.getenv("LLM_BASE_URL", "").rstrip("/"),
        os.getenv("LLM_MODEL", ""),
        os.getenv("LLM_API_KEY", ""),
        float(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
    )


def _extract_json(content: str) -> dict[str, Any]:
    content = content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:].strip()
    return json.loads(content)


def _post_chat(messages: list[dict[str, Any]]) -> dict[str, Any]:
    base_url, model, api_key, timeout = _settings()
    if not base_url or not model:
        raise RuntimeError("LLM no configurado")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    with httpx.Client(timeout=timeout) as client:
        response = client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    return _extract_json(data["choices"][0]["message"]["content"])


def _proof_content(proof: ProofInput) -> list[dict[str, Any]]:
    content_type = proof.content_type or mimetypes.guess_type(proof.filename)[0] or "application/octet-stream"
    raw = Path(proof.path).read_bytes()
    if content_type in {"image/jpeg", "image/png"}:
        b64 = base64.b64encode(raw).decode("ascii")
        return [
            {"type": "text", "text": f"Archivo adjunto: {proof.filename}"},
            {"type": "image_url", "image_url": {"url": f"data:{content_type};base64,{b64}"}},
        ]
    text = raw.decode("utf-8", errors="ignore")[:12000]
    return [{"type": "text", "text": f"Archivo PDF/documento {proof.filename}. Texto extraído: {text}"}]


def verify_proof(narrative: str, proof: ProofInput) -> VerdictResult:
    """Verify one proof against a narrative using an OpenAI-compatible endpoint.

    Never raises: returns pending when configuration, network, parsing, or model output fails.
    """
    try:
        messages = [
            {
                "role": "system",
                "content": "Eres un asistente de seguros. Responde solo JSON en español.",
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Compara la prueba con el relato del siniestro. Devuelve JSON con "
                            "verdict (supports|unclear|contradicts) y rationale (una oración en español).\n\n"
                            f"Relato:\n{narrative}"
                        ),
                    },
                    *_proof_content(proof),
                ],
            },
        ]
        parsed = _post_chat(messages)
        verdict = str(parsed.get("verdict", "")).strip().lower()
        if verdict not in VALID_VERDICTS:
            return pending_verdict()
        rationale = str(parsed.get("rationale") or parsed.get("razon") or "Verificación completada.").strip()
        return VerdictResult(verdict, rationale[:500])
    except Exception:
        return pending_verdict()


def summarize_case(case_payload: dict[str, Any]) -> SummaryResult:
    """Summarize a case using an OpenAI-compatible endpoint. Never raises."""
    try:
        messages = [
            {
                "role": "system",
                "content": "Eres un asistente de seguros. Genera resúmenes claros en español y responde solo JSON.",
            },
            {
                "role": "user",
                "content": (
                    "Resume esta carpeta de siniestro. Devuelve JSON con las claves: "
                    "incident_type, date, location, damage_description, evidence_assessment, "
                    "follow_up_points (lista de pendientes o alertas).\n\n"
                    f"Caso:\n{json.dumps(case_payload, ensure_ascii=False)}"
                ),
            },
        ]
        parsed = _post_chat(messages)
        points = parsed.get("follow_up_points") or []
        if isinstance(points, str):
            points = [points] if points else []
        if not isinstance(points, list):
            points = []
        return SummaryResult(
            incident_type=str(parsed.get("incident_type", "")),
            date=str(parsed.get("date", "")),
            location=str(parsed.get("location", "")),
            damage_description=str(parsed.get("damage_description", "")),
            evidence_assessment=str(parsed.get("evidence_assessment", "")),
            follow_up_points=[str(p) for p in points],
        )
    except Exception:
        return empty_summary()
