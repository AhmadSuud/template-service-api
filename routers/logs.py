from fastapi import APIRouter, HTTPException
from services.log_service import LogService

router = APIRouter()

@router.get("/logs")
def get_delivery_logs(limit: int = 100):
    try:
        return LogService.get_all_logs(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/logs/{event_id}/retry")
def trigger_retry(event_id: str):
    try:
        return LogService.retry_notification(event_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))