from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from services.log_service import LogService
from casbin_enforcer import require_permission

router = APIRouter()

@router.get("/logs")
def get_delivery_logs(
    channel: Optional[str] = Query(default=None, description="Filter by channel: email, sms, whatsapp"),
    status: Optional[str] = Query(default=None, description="Filter by status: PENDING, SENT, FAILED, DELIVERED"),
    search: Optional[str] = Query(default=None, description="Search recipient or event_id"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    from_date: Optional[str] = Query(default=None, description="ISO-8601 start datetime"),
    to_date: Optional[str] = Query(default=None, description="ISO-8601 end datetime"),
    _user=Depends(require_permission('/api/v1/logs', 'GET'))
):
    try:
        return LogService.get_logs(
            channel=channel,
            status=status,
            search=search,
            page=page,
            page_size=page_size,
            from_date=from_date,
            to_date=to_date,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/logs/{event_id}/retry")
def trigger_retry(
    event_id: str,
    _user=Depends(require_permission('/api/v1/logs', 'POST'))
):
    try:
        return LogService.retry_notification(event_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
