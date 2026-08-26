from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

class UserInDB(BaseModel):
    id: UUID
    email: str
    username: str
    password_hash: str
    role: str
    is_active: bool
    created_at: datetime

class UserPublic(BaseModel):
    id: UUID
    email: str
    username: str
    role: str
    is_active: bool

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
