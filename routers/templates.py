from fastapi import APIRouter, HTTPException, Depends
from models.template import TemplateCreate
from services.template_service import TemplateService
from casbin_enforcer import require_permission
from database import get_db_connection

router = APIRouter()


@router.get("/templates")
def get_templates(
    _user=Depends(require_permission('/api/v1/templates', 'GET'))
):
    try:
        return TemplateService.get_all_templates()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/templates")
def create_template(
    template: TemplateCreate,
    _user=Depends(require_permission('/api/v1/templates', 'POST'))
):
    try:
        return TemplateService.create_template(template)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/templates/{template_id}")
def get_template(
    template_id: str,
    _user=Depends(require_permission('/api/v1/templates/*', 'GET'))
):
    try:
        template = TemplateService.get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="Segment not found")
        return template
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/templates/{template_id}")
def delete_template(
    template_id: str,
    _user=Depends(require_permission('/api/v1/templates/*', 'DELETE'))
):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE bni_notification_templates SET is_active = false WHERE id = %s",
            (template_id,)
        )
        conn.commit()
        return {"message": "Segment deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@router.put("/templates/{template_id}")
def update_template(
    template_id: str,
    _user=Depends(require_permission('/api/v1/templates/*', 'PUT'))
):
    raise HTTPException(status_code=501, detail="Not implemented")
