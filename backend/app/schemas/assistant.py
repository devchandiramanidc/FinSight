from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class ToolExecutionResult(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    output: Dict[str, Any]

class AssistantChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class AssistantMessageResponse(BaseModel):
    id: str
    role: str
    content: str
    tool_calls: Optional[List[ToolExecutionResult]] = None
    metrics_grounding: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AssistantChatResponse(BaseModel):
    conversation_id: str
    message: AssistantMessageResponse
    is_demo_mode: bool
    model_used: str

class AssistantConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    messages: List[AssistantMessageResponse]

    class Config:
        from_attributes = True
