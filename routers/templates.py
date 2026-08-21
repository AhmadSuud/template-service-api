from fastapi import APIRouter, HTTPException
from models.template import TemplateCreate
from services.template_service import TemplateService

router = APIRouter()

@router.get("/templates")
def get_templates():
    try:
        return TemplateService.get_all_templates()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/templates")
def create_template(template: TemplateCreate):
    try:
        return TemplateService.create_template(template)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@router.delete("/templates/{template_id}")
def delete_template(template_id: str):
    from database import get_db_connection
    from kafka_producer import kafka_notifier
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Soft delete: Isi kolom deleted_at dengan waktu sekarang
        cursor.execute("UPDATE notification_templates_2 SET deleted_at = NOW() WHERE id = %s", (template_id,))
        conn.commit()
        
        # Beritahu ETL Engine bahwa template dihapus agar cache-nya dibersihkan
        kafka_notifier.send_template_update(event_type='DELETE', template_id=template_id)
        return {"message": "Template deleted successfully"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()
        
# Add this above the @router.post endpoint in routers/templates.py
@router.get("/templates/{template_id}")
def get_template(template_id: str):
    try:
        template = TemplateService.get_template_by_id(template_id)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return template
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        