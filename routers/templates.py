from fastapi import APIRouter, HTTPException, Depends
from models.template import TemplateCreate
from services.template_service import TemplateService
from casbin_enforcer import require_permission
from database import get_db_connection
from kafka_producer import kafka_notifier
from pydantic import BaseModel
from typing import Optional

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
    current_user=Depends(require_permission('/api/v1/templates', 'POST'))
):
    try:
        # Override created_by with authenticated user
        template.created_by = current_user['email']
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
            raise HTTPException(status_code=404, detail="Template not found")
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
            "UPDATE notification_templates_2 SET deleted_at = NOW() WHERE id = %s",
            (template_id,)
        )
        conn.commit()
        kafka_notifier.send_template_update(event_type='DELETE', template_id=template_id)
        return {"message": "Template deleted successfully"}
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
    current_user=Depends(require_permission('/api/v1/templates/*', 'PUT'))
):
    """Stub — maker can edit a draft template (full implementation pending)."""
    raise HTTPException(status_code=501, detail="Not implemented")


@router.post("/templates/{template_id}/submit")
def submit_template(
    template_id: str,
    current_user=Depends(require_permission('/api/v1/templates/*/submit', 'POST'))
):
    """Maker submits a draft template for checker review."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE notification_templates_2
                   SET status = 'pending', submitted_by = %s::uuid
                   WHERE id = %s AND status = 'draft' AND deleted_at IS NULL
                   RETURNING id""",
                (current_user['id'], template_id)
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(
                    status_code=400,
                    detail="Template not found or not in draft status"
                )
            conn.commit()
        return {"message": "Template submitted for review"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


class RejectBody(BaseModel):
    note: Optional[str] = None


@router.post("/templates/{template_id}/approve")
def approve_template(
    template_id: str,
    current_user=Depends(require_permission('/api/v1/templates/*/approve', 'POST'))
):
    """Checker approves a pending template."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE notification_templates_2
                   SET status = 'approved', reviewed_by = %s::uuid, is_active = TRUE
                   WHERE id = %s AND status = 'pending' AND deleted_at IS NULL
                   RETURNING id""",
                (current_user['id'], template_id)
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(
                    status_code=400,
                    detail="Template not found or not in pending status"
                )
            conn.commit()
        return {"message": "Template approved"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@router.post("/templates/{template_id}/reject")
def reject_template(
    template_id: str,
    body: RejectBody,
    current_user=Depends(require_permission('/api/v1/templates/*/reject', 'POST'))
):
    """Checker rejects a pending template, returning it to draft."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE notification_templates_2
                   SET status = 'draft', reviewed_by = %s::uuid, review_note = %s
                   WHERE id = %s AND status = 'pending' AND deleted_at IS NULL
                   RETURNING id""",
                (current_user['id'], body.note, template_id)
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(
                    status_code=400,
                    detail="Template not found or not in pending status"
                )
            conn.commit()
        return {"message": "Template rejected and returned to draft"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()
