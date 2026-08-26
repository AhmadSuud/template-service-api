from fastapi import APIRouter, HTTPException, Depends
from services.log_service import LogService
from casbin_enforcer import require_permission

router = APIRouter()

@router.get("/logs")
def get_delivery_logs(
    limit: int = 100,
    _user=Depends(require_permission('/api/v1/logs', 'GET'))
):
    try:
        return LogService.get_all_logs(limit)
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
