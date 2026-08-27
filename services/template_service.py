from database import get_db_connection
from models.template import TemplateCreate


class TemplateService:
    @staticmethod
    def get_dashboard_stats():
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE kanal = 'email') as email_total,
                    COUNT(*) FILTER (WHERE kanal = 'whatsapp') as wa_total,
                    COUNT(*) FILTER (WHERE kanal = 'sms') as sms_total
                FROM bni_notification_templates
                WHERE is_active = true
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
            cursor.execute("""
                SELECT id, nama_template, kanal, kode_segmen, subject, body, is_active, created_at
                FROM bni_notification_templates
                ORDER BY created_at DESC
            """)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_template(data: TemplateCreate):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO bni_notification_templates
                (nama_template, kanal, kode_segmen, subject, body, is_active)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                data.nama_template, data.kanal, data.kode_segmen,
                data.subject, data.body, data.is_active,
            ))
            created = cursor.fetchone()
            conn.commit()
            return created
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_template_by_id(template_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT * FROM bni_notification_templates WHERE id = %s",
                (template_id,)
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()
