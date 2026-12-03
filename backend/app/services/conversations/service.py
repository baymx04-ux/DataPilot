"""Conversation service: create, list, message, and history management."""

import json
import uuid
from typing import Optional

from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from app.database.models.analysis_run import AnalysisRun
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
        metadata_json=json.dumps(metadata_json) if metadata_json else None,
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


def list_conversation_history(
    db: Session,
    user_id: uuid.UUID,
) -> list[dict]:
    """List conversations with enriched history data for the given user.

    Returns one item per conversation with:
    - conversation id, title, timestamps
    - dataset name (from joined Dataset table)
    - latest message preview and timestamp (from joined Message table)
    - latest analysis run status and question (from joined AnalysisRun table)

    Ownership is enforced: only conversations belonging to the user are
    returned, and datasets are also filtered by user ownership.
    """
    # Subquery for the latest message per conversation
    latest_message_subq = (
        db.query(
            Message.conversation_id,
            func.max(Message.created_at).label("max_created_at"),
        )
        .group_by(Message.conversation_id)
        .subquery()
    )

    latest_message = (
        db.query(
            Message.conversation_id,
            Message.content.label("latest_message_content"),
            Message.created_at.label("latest_message_at"),
        )
        .join(
            latest_message_subq,
            (Message.conversation_id == latest_message_subq.c.conversation_id)
            & (Message.created_at == latest_message_subq.c.max_created_at),
        )
        .subquery()
    )

    # Subquery for the latest analysis run per conversation
    latest_analysis_subq = (
        db.query(
            AnalysisRun.conversation_id,
            func.max(AnalysisRun.created_at).label("max_created_at"),
        )
        .group_by(AnalysisRun.conversation_id)
        .subquery()
    )

    latest_analysis = (
        db.query(
            AnalysisRun.conversation_id,
            AnalysisRun.status.label("analysis_status"),
            AnalysisRun.question.label("analysis_question"),
        )
        .join(
            latest_analysis_subq,
            (
                AnalysisRun.conversation_id == latest_analysis_subq.c.conversation_id
            )
            & (
                AnalysisRun.created_at == latest_analysis_subq.c.max_created_at
            ),
        )
        .subquery()
    )

    results = (
        db.query(
            Conversation.id,
            Conversation.dataset_id,
            Conversation.title,
            Conversation.created_at,
            Conversation.updated_at,
            Dataset.name.label("dataset_name"),
            latest_message.c.latest_message_content,
            latest_message.c.latest_message_at,
            latest_analysis.c.analysis_status,
            latest_analysis.c.analysis_question,
        )
        .join(Dataset, Conversation.dataset_id == Dataset.id)
        .outerjoin(latest_message, Conversation.id == latest_message.c.conversation_id)
        .outerjoin(
            latest_analysis, Conversation.id == latest_analysis.c.conversation_id
        )
        .filter(Conversation.user_id == user_id)
        .filter(Dataset.user_id == user_id)
        .order_by(Conversation.updated_at.desc().nullslast())
        .all()
    )

    return [
        {
            "id": str(row.id),
            "dataset_id": str(row.dataset_id),
            "dataset_name": row.dataset_name,
            "title": row.title,
            "latest_message_preview": (
                row.latest_message_content[:200] + "..."
                if row.latest_message_content
                and len(row.latest_message_content) > 200
                else row.latest_message_content
            ),
            "latest_message_at": (
                row.latest_message_at.isoformat()
                if row.latest_message_at
                else None
            ),
            "analysis_status": row.analysis_status,
            "analysis_question": row.analysis_question,
            "created_at": row.created_at.isoformat() if row.created_at else "",
            "updated_at": (
                row.updated_at.isoformat() if row.updated_at else None
            ),
        }
        for row in results
    ]
