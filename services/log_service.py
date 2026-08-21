from database import get_db_connection
from kafka_producer import kafka_notifier

class LogService:
    @staticmethod
    def get_all_logs(limit: int = 100):
        """Mengambil data riwayat pengiriman notifikasi terbaru"""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    event_id, template_id, channel, recipient, subject, 
                    status, error_message, sent_at, created_at
                FROM notification_logs
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def retry_notification(event_id: str):
        """Mencari payload asli dan menembakkannya kembali ke Kafka"""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT payload FROM notification_logs 
                WHERE event_id = %s AND payload IS NOT NULL
                ORDER BY created_at DESC LIMIT 1
            """, (event_id,))
            record = cursor.fetchone()
            
            if not record or not record.get('payload'):
                raise ValueError(f"Payload asli tidak ditemukan untuk event_id: {event_id}")
                
            original_payload = record['payload']
            
            # Panggil fungsi producer yang baru kita buat
            kafka_notifier.send_retry_message(event_id, original_payload)
            
            return {"message": "Proses Retry berhasil masuk ke antrean", "event_id": event_id}
        finally:
            cursor.close()
            conn.close()