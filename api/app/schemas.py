"""The contracts. The UI, the evaluation script and the tests all depend on these
shapes; changes are additive only (new optional fields), recorded in ADR 0003.

`Answer` is what the model must produce (section 3.4). `AskResponse` is what
the API returns to the UI and to eval/run_eval.py. The model's `reasoning` is
never sent to the user.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Passage(BaseModel):
    """One retrieved chunk, as the retriever hands it to the generator."""

    chunk_id: str
    text: str
    document_id: str | None = None
    source: str
    section: str
    page: int | None = None
    page_end: int | None = None
    score: float = Field(description="Similarity, higher is closer (1 - cosine distance).")
    doc_version: str | None = None
    superseded: bool = False
    clauses: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    source: str
    section: str
    page: int | None = None


class Answer(BaseModel):
    """The model's output contract. Send its JSON schema to the model, then validate."""

    reasoning: str
    answer: str
    citations: list[Citation]
    answered_from_context: bool
    confidence: Literal["high", "medium", "low"]


class RetrievedRef(BaseModel):
    """What the response says was retrieved. eval/run_eval.py scores against this."""

    chunk_id: str
    document_id: str | None = None
    source: str
    section: str
    page: int | None = None
    page_end: int | None = None
    score: float
    doc_version: str | None = None
    superseded: bool = False
    # clause numbers the chunk contains ("5.4"), so a golden passage named by clause
    # can be matched (docs/PIPELINE.md, "Evaluation method")
    clauses: list[str] = Field(default_factory=list)


class AskResponse(BaseModel):
    request_id: str
    answer: str
    citations: list[Citation]
    answered_from_context: bool
    confidence: Literal["high", "medium", "low"]
    retrieved: list[RetrievedRef]
    provider: str
    # Additive (ADR 0003): true when this answer came from the semantic cache. The UI
    # shows a cache chip for it.
    cached: bool = False
    trace_id: str | None = None
