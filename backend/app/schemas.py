from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ClientCreate(BaseModel):
    client_name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    policy_number: str = Field(min_length=1)


class AnswerUpsert(BaseModel):
    answer: str = Field(min_length=1)


class StatusUpdate(BaseModel):
    status: Literal["in_review", "sent", "closed"]


class ClientOut(BaseModel):
    id: int
    name: str
    phone: str
    policy_number: str


class AnswerOut(BaseModel):
    question_id: str
    label: str
    answer: str
    position: int


class ProofOut(BaseModel):
    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    verdict: str
    verdict_rationale: str
    file_url: str


class CaseOut(BaseModel):
    id: int
    reference: str
    token: str
    status: str
    client: ClientOut
    answers: list[AnswerOut]
    proofs: list[ProofOut]
    summary: dict[str, Any] | None
    submitted_at: str | None
    created_at: str
    updated_at: str
    question_flow: list[dict[str, Any]] | None = None


class CaseCreateOut(BaseModel):
    token: str
    client_link: str
    case: CaseOut


class AgentCaseListItem(BaseModel):
    id: int
    reference: str
    client_name: str
    incident_type: str | None
    submitted_at: str | None
    created_at: str
    verification_status: str
    status: str
    client_link: str


class SummaryResult(BaseModel):
    incident_type: str = ""
    date: str = ""
    location: str = ""
    damage_description: str = ""
    evidence_assessment: str = ""
    follow_up_points: list[str] = []
