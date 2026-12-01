"""Conversation service: create, list, and message management."""

import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.message import Message


def create_conversation(
    db: Session,
    user_id: uuid.UUID,
    dataset_id: uuid.UUID,
    title: Optional[str] = None,
) -> Conversation:
    """Create a new conversation for a dataset owned by the user.

    Enforces ownership: the dataset must belong to the user.
    """
    dataset = (
        db.query(Dataset)
        .filter(Dataset.id == dataset_id, Dataset.user_id == user_id)
        .first()
    )
    if dataset is None:
        raise ValueError("Dataset not found or not owned by user")

    conversation = Conversation(
        id=uuid.uuid4(),
        user_id=user_id,
        dataset_id=dataset_id,
        title=title,
    )
    db.add(conversation)
    db.flush()
    return conversation


def list_conversations(
    db: Session,
    user_id: uuid.UUID,
) -> list[Conversation]:
    """List all conversations for a user, most recent first."""
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc().nullslast())
        .all()
    )


def get_conversation(
    db: Session,
    user_id: uuid.UUID,
    conversation_id: uuid.UUID,
) -> Optional[Conversation]:
    """Get a conversation by ID, enforcing user ownership."""
    return (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
        .first()
    )


def add_message(
    db: Session,
    conversation: Conversation,
    role: str,
    content: str,
    metadata_json: Optional[dict] = None,
) -> Message:
    """Add a message to a conversation."""
    message = Message(
        id=uuid.uuid4(),
        conversation_id=conversation.id,
        role=role,
        content=content,
        metadata_json=metadata_json,
    )
    db.add(message)
    db.flush()
    return message


def get_messages(
    db: Session,
    conversation: Conversation,
) -> list[Message]:
    """Get all messages for a conversation, oldest first."""
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .all()
    )
