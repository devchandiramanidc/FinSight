from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.assistant import AssistantConversation, AssistantMessage
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationResponse
)
from app.services import assistant_service

router = APIRouter()

@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(
    request: AssistantChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Processes natural language questions grounded in user financial records."""
    return assistant_service.execute_assistant_query(db, current_user, request)

@router.get("/conversations", response_model=List[dict])
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lists user assistant conversations."""
    convs = db.query(AssistantConversation).filter(AssistantConversation.user_id == current_user.id).order_by(AssistantConversation.created_at.desc()).all()
    return [{"id": c.id, "title": c.title, "created_at": c.created_at} for c in convs]

@router.get("/conversations/{conv_id}", response_model=AssistantConversationResponse)
def get_conversation(
    conv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetches full chat history for a conversation."""
    conv = db.query(AssistantConversation).filter(
        AssistantConversation.id == conv_id,
        AssistantConversation.user_id == current_user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv
