from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str

    model_config = {"extra": "allow"}


class ChatMetadata(BaseModel):
    user_email: str
    user_gid: str
    integrator: str
    conv_id: str
    session_id: str

    model_config = {"extra": "allow"}


class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage] = Field(..., min_length=1)
    metadata: ChatMetadata
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_completion_tokens: int = Field(default=1000, gt=0)
    stream: bool = False

    model_config = {"extra": "allow"}
