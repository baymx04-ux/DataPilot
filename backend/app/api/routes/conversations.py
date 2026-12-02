"""Conversation routes: create, list, and messages."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.database.models.conversation import Conversation
from app.database.models.message import Message
from app.database.models.user import User
from app.services.conversations import service
from app.schemas.conversations import (
    ConversationCreate,
    ConversationRead,
    MessageCreate,
    MessageRead,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationRead, status_code=201)
def create_conversation(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_in: ConversationCreate,
    db: Session = Depends(get_db),
) -> ConversationRead:
    """Create a new conversation for a dataset owned by the user."""
    try:
        dataset_id = uuid.UUID(conversation_in.dataset_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid dataset ID",
        )

    try:
        conversation = service.create_conversation(
            db,
            current_user.id,
            dataset_id,
            title=conversation_in.title,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    db.commit()
    db.refresh(conversation)

    return ConversationRead(
        id=str(conversation.id),
        dataset_id=str(conversation.dataset_id),
        title=conversation.title,
        created_at=conversation.created_at.isoformat()
        if conversation.created_at
        else "",
        updated_at=conversation.updated_at.isoformat()
        if conversation.updated_at
        else None,
    )


@router.get("", response_model=list[ConversationRead])
def list_conversations(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> list[ConversationRead]:
    """List all conversations for the authenticated user, most recent first."""
    conversations = service.list_conversations(db, current_user.id)
    return [
        ConversationRead(
            id=str(c.id),
            dataset_id=str(c.dataset_id),
            title=c.title,
            created_at=c.created_at.isoformat() if c.created_at else "",
            updated_at=c.updated_at.isoformat() if c.updated_at else None,
        )
        for c in conversations
    ]


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
def get_messages(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> list[MessageRead]:
    """Get all messages for a conversation, oldest first."""
    conversation = service.get_conversation(db, current_user.id, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    messages = service.get_messages(db, conversation)
    return [
        MessageRead(
            id=str(m.id),
            conversation_id=str(m.conversation_id),
            role=m.role,
            content=m.content,
            metadata_json=m.metadata_json,
            created_at=m.created_at.isoformat() if m.created_at else "",
        )
        for m in messages
    ]


@router.get("/{conversation_id}", response_model=ConversationRead)
def get_conversation(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> ConversationRead:
    """Get a conversation by ID. Ownership is enforced."""
    conversation = service.get_conversation(db, current_user.id, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return ConversationRead(
        id=str(conversation.id),
        dataset_id=str(conversation.dataset_id),
        title=conversation.title,
        created_at=conversation.created_at.isoformat()
        if conversation.created_at
        else "",
        updated_at=conversation.updated_at.isoformat()
        if conversation.updated_at
        else None,
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> None:
    """Delete a conversation owned by the user.

    Messages and analysis runs cascade-delete per model configuration.
    """
    conversation = service.get_conversation(db, current_user.id, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    db.delete(conversation)
    db.commit()


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=201,
)
def add_message(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_id: Annotated[uuid.UUID, Path(...)],
    message_in: MessageCreate,
    db: Session = Depends(get_db),
) -> MessageRead:
    """Add a message to a conversation owned by the user."""
    conversation = service.get_conversation(db, current_user.id, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    message = service.add_message(
        db,
        conversation,
        role=message_in.role,
        content=message_in.content,
    )
    db.commit()
    db.refresh(message)

    return MessageRead(
        id=str(message.id),
        conversation_id=str(message.conversation_id),
        role=message.role,
        content=message.content,
        metadata_json=message.metadata_json,
        created_at=message.created_at.isoformat() if message.created_at else "",
    )
