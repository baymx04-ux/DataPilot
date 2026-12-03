"""Pydantic schemas for conversations and messages."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    dataset_id: str
    title: str | None = None


class ConversationRead(BaseModel):
    id: str
    dataset_id: str
    title: str | None
    created_at: str
    updated_at: str | None

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    role: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1, max_length=50000)


class MessageRead(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    metadata_json: dict[str, Any] | None
    created_at: str

    model_config = {"from_attributes": True}
