"""Chat, citation, and conversation schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Citation(BaseModel):
    citation_id: str
    chunk_id: str
    source_filename: str
    document_title: str
    document_code: str
    document_category: str
    section_number: str
    section_title: str
    page_number: int
    page_end: int | None = None
    excerpt: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    retrieval_method: str
    content_role: str = "core_policy"
    data_quality_flags: list[str] = Field(default_factory=list)


class UsageMetrics(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    retrieval_latency_ms: float = 0.0
    generation_latency_ms: float = 0.0
    total_latency_ms: float = 0.0
    llm_provider: str = ""
    llm_model: str = ""


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=100)
    category_filter: str | None = Field(default=None, max_length=64)
    retrieval_strategy: str | None = Field(default=None, pattern="^(dense|bm25|hybrid)$")


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    query: str
    standalone_query: str
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    abstained: bool = False
    ambiguity_flagged: bool = False
    follow_up_suggestions: list[str] = Field(default_factory=list)
    retrieval_strategy: str
    usage: UsageMetrics


class MessageRecord(BaseModel):
    message_id: str
    conversation_id: str
    role: str
    content: str
    standalone_query: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    abstained: bool = False
    ambiguity_flagged: bool = False
    follow_up_suggestions: list[str] = Field(default_factory=list)
    usage: UsageMetrics | None = None
    feedback_rating: str | None = None
    created_at: str


class ConversationSummary(BaseModel):
    conversation_id: str
    title: str
    preview: str
    message_count: int
    created_at: str
    updated_at: str


class ConversationDetail(BaseModel):
    conversation_id: str
    title: str
    created_at: str
    updated_at: str
    messages: list[MessageRecord] = Field(default_factory=list)
