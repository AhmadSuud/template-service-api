from fastapi import APIRouter, HTTPException
from services.template_service import TemplateService

router = APIRouter()

@router.get("/dashboard/stats")
def get_stats():
    try:
        stats = TemplateService.get_dashboard_stats()
        return {
            "total": stats['total'],
            "email": stats['email_total'],
            "whatsapp": stats['wa_total'],
            "sms": stats['sms_total']
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))