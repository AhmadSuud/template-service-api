from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

class TemplateBase(BaseModel):
    name: str
    channel: str
    subject: Optional[str] = ""
    body: str
    variables: Optional[Dict[str, Any]] = {}
    is_active: bool = True
    metadatas: Optional[Dict[str, Any]] = {}
    attachments: Optional[Dict[str, Any]] = {}

class TemplateCreate(TemplateBase):
    created_by: str = "admin"

class TemplateResponse(TemplateBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True
        