"""Conversation routes: create, list, messages, and analysis."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_orchestrator
from app.core.csrf import require_csrf
from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.message import Message
from app.database.models.user import User
from app.services.conversations import service
from app.services.orchestrator.service import OrchestratorService
from app.schemas.conversations import (
    ConversationCreate,
    ConversationHistoryItem,
    ConversationRead,
    MessageCreate,
    MessageRead,
)
from app.services.orchestrator.schemas import AnalysisRunResponse

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationRead, status_code=201)
def create_conversation(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_in: ConversationCreate,
    db: Session = Depends(get_db),
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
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


@router.get("/history", response_model=list[ConversationHistoryItem])
def list_conversation_history_endpoint(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> list[ConversationHistoryItem]:
    """List conversations with enriched history data for the authenticated user.

    Returns conversation title, dataset name, latest message preview,
    and latest analysis run status so users can revisit completed analyses.
    """
    history_items = service.list_conversation_history(db, current_user.id)
    return [ConversationHistoryItem(**item) for item in history_items]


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
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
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


@router.post(
    "/{conversation_id}/analyze",
    response_model=dict,
    status_code=200,
)
async def analyze(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_id: Annotated[uuid.UUID, Path(...)],
    message_in: MessageCreate,
    db: Session = Depends(get_db),
    orchestrator: OrchestratorService = Depends(get_orchestrator),
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
) -> dict:
    """Ask a question: store user message, run the full analysis pipeline,
    store the assistant response, and return the analysis result.

    This is the single entry point for triggering a real analysis:
    INSPECT → PLAN → GENERATE → VALIDATE → EXECUTE → OBSERVE → VERIFY →
    RESPOND → FINISH.
    """
    conversation = service.get_conversation(db, current_user.id, conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Load the dataset for this conversation, enforcing ownership and deletion state
    dataset = (
        db.query(Dataset)
        .filter(
            Dataset.id == conversation.dataset_id,
            Dataset.user_id == current_user.id,
            Dataset.deleted_at.is_(None),
        )
        .first()
    )
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )

    # Store the user message; analysis requests are always a user turn
    user_message = service.add_message(
        db,
        conversation,
        role="user",
        content=message_in.content,
    )

    # Run the full orchestrated analysis pipeline
    run_response = await orchestrator.run_analysis(
        db=db,
        user=current_user,
        dataset=dataset,
        conversation=conversation,
        question=message_in.content,
    )

    # Link the user message to the analysis run
    run_record = (
        db.query(AnalysisRun)
        .filter_by(id=run_response.run_id)
        .first()
    )
    if run_record is not None:
        run_record.user_message_id = user_message.id
        db.add(run_record)

    # Store the assistant response message
    assistant_content = (
        run_response.answer or run_response.error_message or ""
    )
    assistant_message = service.add_message(
        db,
        conversation,
        role="assistant",
        content=assistant_content,
        metadata_json={
            "run_id": str(run_response.run_id),
            "status": run_response.status,
            "verification_status": run_response.verification_status,
        },
    )
    db.commit()
    db.refresh(assistant_message)

    return {
        "run_id": str(run_response.run_id),
        "status": run_response.status,
        "answer": run_response.answer,
        "verification_status": run_response.verification_status,
        "error_message": run_response.error_message,
        "attempt_count": run_response.attempt_count,
        "conversation_id": str(run_response.conversation_id),
        "assistant_message_id": str(assistant_message.id),
        # Structured result data derived from actual execution output.
        "table": run_response.table.model_dump()
        if run_response.table is not None
        else None,
        "chart_spec": run_response.chart_spec.model_dump()
        if run_response.chart_spec is not None
        else None,
        "method_details": run_response.method_details.model_dump()
        if run_response.method_details is not None
        else None,
        "verification": run_response.verification.model_dump()
        if run_response.verification is not None
        else None,
    }
