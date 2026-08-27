from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from models.delivery import (
    RateLimitUpdate,
    RetryConfigUpdate,
    ChannelConfigUpdate,
    ChannelAccountCreate,
    ChannelAccountUpdate,
)
from services.delivery_service import DeliveryService
from casbin_enforcer import require_permission

router = APIRouter()

VALID_CHANNELS = {'email', 'whatsapp', 'sms'}


# ── Rate Limits ───────────────────────────────────────────────────────────────

@router.get("/delivery/rate-limits")
def get_rate_limits(
    _user=Depends(require_permission('/api/v1/delivery/rate-limits', 'GET'))
):
    try:
        return DeliveryService.get_rate_limits()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/delivery/rate-limits/{channel}")
def update_rate_limit(
    channel: str,
    data: RateLimitUpdate,
    _user=Depends(require_permission('/api/v1/delivery/rate-limits/*', 'PUT'))
):
    if channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel. Must be one of: {', '.join(VALID_CHANNELS)}")
    try:
        return DeliveryService.upsert_rate_limit(channel, data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Retry Configs ─────────────────────────────────────────────────────────────

@router.get("/delivery/retry-configs")
def get_retry_configs(
    _user=Depends(require_permission('/api/v1/delivery/retry-configs', 'GET'))
):
    try:
        return DeliveryService.get_retry_configs()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/delivery/retry-configs/{channel}")
def update_retry_config(
    channel: str,
    data: RetryConfigUpdate,
    _user=Depends(require_permission('/api/v1/delivery/retry-configs/*', 'PUT'))
):
    if channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel. Must be one of: {', '.join(VALID_CHANNELS)}")
    try:
        return DeliveryService.upsert_retry_config(channel, data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Channel Configs ───────────────────────────────────────────────────────────

@router.get("/delivery/channel-configs")
def get_channel_configs(
    _user=Depends(require_permission('/api/v1/delivery/channel-configs', 'GET'))
):
    try:
        return DeliveryService.get_channel_configs()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/delivery/channel-configs/{channel}")
def update_channel_config(
    channel: str,
    data: ChannelConfigUpdate,
    _user=Depends(require_permission('/api/v1/delivery/channel-configs/*', 'PUT'))
):
    if channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel. Must be one of: {', '.join(VALID_CHANNELS)}")
    try:
        return DeliveryService.upsert_channel_config(channel, data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Channel Accounts ──────────────────────────────────────────────────────────

@router.get("/delivery/accounts")
def get_accounts(
    channel: Optional[str] = Query(None),
    _user=Depends(require_permission('/api/v1/delivery/accounts', 'GET'))
):
    if channel and channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel. Must be one of: {', '.join(VALID_CHANNELS)}")
    try:
        return DeliveryService.get_accounts(channel)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/delivery/accounts", status_code=201)
def create_account(
    data: ChannelAccountCreate,
    _user=Depends(require_permission('/api/v1/delivery/accounts', 'POST'))
):
    if data.channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel. Must be one of: {', '.join(VALID_CHANNELS)}")
    try:
        return DeliveryService.create_account(data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/delivery/accounts/{account_id}")
def update_account(
    account_id: str,
    data: ChannelAccountUpdate,
    _user=Depends(require_permission('/api/v1/delivery/accounts/*', 'PUT'))
):
    try:
        result = DeliveryService.update_account(account_id, data)
        if result is None:
            raise HTTPException(status_code=404, detail="Account not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/delivery/accounts/{account_id}", status_code=204)
def delete_account(
    account_id: str,
    _user=Depends(require_permission('/api/v1/delivery/accounts/*', 'DELETE'))
):
    try:
        deleted = DeliveryService.delete_account(account_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Account not found")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
