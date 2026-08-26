from database import get_db_connection
from kafka_producer import kafka_notifier

class LogService:
    @staticmethod
    def get_logs(
        channel: str | None = None,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 50,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            conditions: list[str] = []
            params: list = []

            if channel:
                conditions.append("channel = %s")
                params.append(channel.lower())
            if status:
                conditions.append("status = %s")
                params.append(status.upper())
            if search:
                conditions.append("(recipient ILIKE %s OR event_id ILIKE %s)")
                params.extend([f'%{search}%', f'%{search}%'])
            if from_date:
                conditions.append("created_at >= %s")
                params.append(from_date)
            if to_date:
                conditions.append("created_at <= %s")
                params.append(to_date)

            where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            cursor.execute(f"SELECT COUNT(*) FROM notification_logs {where}", params)
            total = int(cursor.fetchone()['count'])

            offset = (page - 1) * page_size
            cursor.execute(f"""
                SELECT
                    id, event_id, template_id, channel, recipient, subject,
                    status, error_message, payload, sent_at,
                    created_at, updated_at, retry_count
                FROM notification_logs
                {where}
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            """, params + [page_size, offset])

            rows = cursor.fetchall()
            data = []
            for row in rows:
                d = dict(row)
                for key in ('id', 'template_id'):
                    if d.get(key) is not None:
                        d[key] = str(d[key])
                for key in ('sent_at', 'created_at', 'updated_at'):
                    if d.get(key) is not None:
                        d[key] = d[key].isoformat()
                data.append(d)

            return {'data': data, 'total': total, 'page': page, 'page_size': page_size}
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def retry_notification(event_id: str):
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
            kafka_notifier.send_retry_message(event_id, original_payload)

            return {"message": "Proses Retry berhasil masuk ke antrean", "event_id": event_id}
        finally:
            cursor.close()
            conn.close()
