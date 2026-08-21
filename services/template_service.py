import uuid
import json
from database import get_db_connection
from models.template import TemplateCreate
from kafka_producer import kafka_notifier

class TemplateService:
    @staticmethod
    def get_dashboard_stats():
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE channel = 'email') as email_total,
                    COUNT(*) FILTER (WHERE channel = 'wa') as wa_total,
                    COUNT(*) FILTER (WHERE channel = 'sms') as sms_total
                FROM notification_templates_2
                WHERE deleted_at IS NULL
            """)
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_all_templates():
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM notification_templates_2 WHERE deleted_at IS NULL ORDER BY created_at DESC")
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_template(data: TemplateCreate):
        conn = get_db_connection()
        cursor = conn.cursor()
        new_id = str(uuid.uuid4())
        try:
            cursor.execute("""
                INSERT INTO notification_templates_2 
                (id, name, channel, subject, body, variables, is_active, metadatas, attachments, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                new_id, data.name, data.channel, data.subject, data.body, 
                json.dumps(data.variables), data.is_active, json.dumps(data.metadatas), 
                json.dumps(data.attachments), data.created_by
            ))
            created_template = cursor.fetchone()
            conn.commit()

            # Panggil Kafka agar ETL Engine tahu ada template baru
            kafka_notifier.send_template_update(
                event_type='CREATE', 
                template_id=new_id, 
                data=dict(created_template)
            )
            return created_template
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
            
        # Add this inside the TemplateService class
    @staticmethod
    def get_template_by_id(template_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT * FROM notification_templates_2 WHERE id = %s AND deleted_at IS NULL",
                (template_id,)
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()