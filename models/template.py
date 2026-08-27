from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class TemplateBase(BaseModel):
    nama_template: str
    kanal: str
    kode_segmen: Optional[str] = None
    subject: Optional[str] = None
    body: str
    is_active: bool = True


class TemplateCreate(TemplateBase):
    pass


class TemplateResponse(TemplateBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
