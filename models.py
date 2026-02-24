from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=4000)


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatResponse(BaseModel):
    natural_language_answer: str
    sql_query: str
    token_usage: TokenUsage
    latency_ms: int
    model: str


class SessionMessage(BaseModel):
    role: str
    content: str


class LLMResult(BaseModel):
    natural_language_answer: str
    sql_query: str
    token_usage: TokenUsage
    model: str
    raw: Optional[Dict] = None


class SQLHint(BaseModel):
    sql_query: str
    reason: str


class IntentResult(BaseModel):
    intent: str
    hint: Optional[SQLHint] = None


class LLMInput(BaseModel):
    session_messages: List[SessionMessage]
    user_message: str
    sql_hint: Optional[str] = None
