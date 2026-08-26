from fastapi import APIRouter, HTTPException, Depends
from services.template_service import TemplateService
from casbin_enforcer import require_permission

router = APIRouter()

@router.get("/dashboard/stats")
def get_stats(
    _user=Depends(require_permission('/api/v1/dashboard/stats', 'GET'))
):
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
