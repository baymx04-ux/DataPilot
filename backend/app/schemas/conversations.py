"""Pydantic schemas for conversations and messages."""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ConversationCreate(BaseModel):
    dataset_id: str
    title: str | None = Field(default=None, max_length=255)


class ConversationRead(BaseModel):
    id: str
    dataset_id: str
    title: str | None
    created_at: str
    updated_at: str | None

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=50000)

    @field_validator("content")
    @classmethod
    def _validate_content_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content must not be blank")
        return value


class MessageRead(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    metadata_json: dict[str, Any] | None
    created_at: str

    model_config = {"from_attributes": True}

    @field_validator("metadata_json", mode="before")
    @classmethod
    def _parse_metadata_json(cls, value: Any) -> dict[str, Any] | None:
        """Deserialize JSON text stored in the Message.metadata_json column."""
        if value is None or isinstance(value, dict):
            return value
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return None
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError("metadata_json must be valid JSON") from exc
            if parsed is None:
                return None
            if not isinstance(parsed, dict):
                raise ValueError("metadata_json must decode to a JSON object")
            return parsed
        raise ValueError("metadata_json must be a dict, JSON string, or None")


class ConversationHistoryItem(BaseModel):
    """Enriched conversation summary for the history page.

    Includes dataset association, latest message preview, and analysis
    run status so users can revisit completed analyses without rerunning.
    """

    id: str
    dataset_id: str
    dataset_name: str
    title: str | None
    latest_message_preview: str | None
    latest_message_at: str | None
    analysis_status: str | None
    analysis_question: str | None
    created_at: str
    updated_at: str | None

    model_config = {"from_attributes": True}
