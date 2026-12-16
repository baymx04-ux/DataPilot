"""Unit tests for conversation and message Pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.conversations import (
    ConversationCreate,
    MessageCreate,
    MessageRead,
)


def test_message_read_parses_json_string_metadata() -> None:
    msg = MessageRead(
        id="msg-1",
        conversation_id="conv-1",
        role="assistant",
        content="Done",
        metadata_json='{"run_id": "abc", "status": "completed", "verification_status": null}',
        created_at="2026-12-16T00:00:00Z",
    )
    assert msg.metadata_json == {
        "run_id": "abc",
        "status": "completed",
        "verification_status": None,
    }


def test_message_read_accepts_dict_and_none_metadata() -> None:
    msg_dict = MessageRead(
        id="msg-1",
        conversation_id="conv-1",
        role="assistant",
        content="Done",
        metadata_json={"run_id": "abc"},
        created_at="2026-12-16T00:00:00Z",
    )
    assert msg_dict.metadata_json == {"run_id": "abc"}

    msg_none = MessageRead(
        id="msg-2",
        conversation_id="conv-1",
        role="user",
        content="Hi",
        metadata_json=None,
        created_at="2026-12-16T00:00:00Z",
    )
    assert msg_none.metadata_json is None


def test_message_read_rejects_invalid_metadata_json() -> None:
    with pytest.raises(ValidationError):
        MessageRead(
            id="msg-1",
            conversation_id="conv-1",
            role="assistant",
            content="Done",
            metadata_json="{not-valid-json",
            created_at="2026-12-16T00:00:00Z",
        )

    with pytest.raises(ValidationError):
        MessageRead(
            id="msg-1",
            conversation_id="conv-1",
            role="assistant",
            content="Done",
            metadata_json="[1, 2, 3]",
            created_at="2026-12-16T00:00:00Z",
        )


def test_message_create_validates_role_content_and_length() -> None:
    msg = MessageCreate(role="user", content="What is the average age?")
    assert msg.role == "user"
    assert MessageCreate(role="assistant", content="The average is 27.5.").role == "assistant"

    with pytest.raises(ValidationError):
        MessageCreate(role="system", content="hello")

    with pytest.raises(ValidationError):
        MessageCreate(role="user", content="   ")

    with pytest.raises(ValidationError):
        MessageCreate(role="user", content="")

    with pytest.raises(ValidationError):
        MessageCreate(role="user", content="x" * 50001)


def test_conversation_create_validates_title_length() -> None:
    ok = ConversationCreate(dataset_id="ds-1", title="A" * 255)
    assert ok.title is not None and len(ok.title) == 255

    with pytest.raises(ValidationError):
        ConversationCreate(dataset_id="ds-1", title="A" * 256)
