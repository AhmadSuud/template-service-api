from fastapi import APIRouter, HTTPException, Depends, Query
from services.template_service import TemplateService
from services.dashboard_service import DashboardService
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


@router.get("/dashboard/overview")
def get_overview(
    _user=Depends(require_permission('/api/v1/dashboard/overview', 'GET'))
):
    try:
        return DashboardService.get_overview()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/trend")
def get_trend(
    days: int = Query(default=7, ge=1, le=90),
    _user=Depends(require_permission('/api/v1/dashboard/trend', 'GET'))
):
    try:
        return DashboardService.get_trend(days=days)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/channel-performance")
def get_channel_performance(
    _user=Depends(require_permission('/api/v1/dashboard/channel-performance', 'GET'))
):
    try:
        return DashboardService.get_channel_performance()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/top-templates")
def get_top_templates(
    limit: int = Query(default=5, ge=1, le=20),
    _user=Depends(require_permission('/api/v1/dashboard/top-templates', 'GET'))
):
    try:
        return DashboardService.get_top_templates(limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/status-distribution")
def get_status_distribution(
    _user=Depends(require_permission('/api/v1/dashboard/status-distribution', 'GET'))
):
    try:
        return DashboardService.get_status_distribution()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
