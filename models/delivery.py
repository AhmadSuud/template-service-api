from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime


QueueBehavior = Literal['delay', 'reject']
DbFinalAction = Literal['drop', 'dead_letter', 'alert']


class RateLimitUpdate(BaseModel):
    is_enabled: bool = True
    queue_behavior: QueueBehavior
    throttle_ms: int = Field(ge=0, default=0)


class RateLimitResponse(BaseModel):
    channel: str
    is_enabled: bool
    queue_behavior: QueueBehavior
    throttle_ms: int
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Retry ────────────────────────────────────────────────────────────────────

class RetryConfigUpdate(BaseModel):
    enabled: bool = True
    max_retries: int = Field(ge=1, default=3)
    initial_delay_seconds: int = Field(ge=1, default=5)
    final_action: DbFinalAction = 'alert'


class RetryConfigResponse(RetryConfigUpdate):
    id: int
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Channel Config ────────────────────────────────────────────────────────────

class ChannelCapabilityItem(BaseModel):
    key: str
    label: str
    description: str
    enabled: bool


class ChannelConfigUpdate(BaseModel):
    enabled: bool = True
    capabilities: list[ChannelCapabilityItem]


class ChannelConfigResponse(ChannelConfigUpdate):
    channel: str
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Channel Accounts ──────────────────────────────────────────────────────────

class ChannelAccountCreate(BaseModel):
    channel: str
    name: str
    is_default: bool = False
    enabled: bool = True
    config: dict = Field(default_factory=dict)


class ChannelAccountUpdate(BaseModel):
    name: str
    is_default: bool = False
    enabled: bool = True
    config: dict = Field(default_factory=dict)


class ChannelAccountResponse(BaseModel):
    id: str
    channel: str
    name: str
    is_default: bool
    enabled: bool
    config: dict
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
