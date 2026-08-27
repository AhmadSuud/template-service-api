from database import get_db_connection


class DashboardService:

    @staticmethod
    def get_overview() -> dict:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        COUNT(*) AS total_sent,
                        COUNT(*) FILTER (WHERE status IN ('DELIVERED','OPENED','CLICKED','READ')) AS total_delivered,
                        COUNT(*) FILTER (WHERE status = 'FAILED') AS total_failed,
                        COUNT(*) FILTER (WHERE status = 'BOUNCED') AS total_bounced,
                        COUNT(*) FILTER (WHERE channel = 'email') AS email_total,
                        COUNT(*) FILTER (WHERE channel = 'whatsapp') AS wa_total,
                        COUNT(*) FILTER (WHERE channel = 'sms') AS sms_total,
                        COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '24 hours') AS last_24h,
                        COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '24 hours'
                            AND status IN ('DELIVERED','OPENED','CLICKED','READ')) AS last_24h_delivered
                    FROM notification_logs
                """)
                row = cur.fetchone()
                total = row['total_sent'] or 0
                delivered = row['total_delivered'] or 0
                return {
                    "total_sent": total,
                    "total_delivered": delivered,
                    "total_failed": row['total_failed'] or 0,
                    "total_bounced": row['total_bounced'] or 0,
                    "delivery_rate": round(delivered / total * 100, 1) if total > 0 else 0.0,
                    "email_total": row['email_total'] or 0,
                    "wa_total": row['wa_total'] or 0,
                    "sms_total": row['sms_total'] or 0,
                    "last_24h": row['last_24h'] or 0,
                    "last_24h_delivered": row['last_24h_delivered'] or 0,
                }

    @staticmethod
    def get_trend(days: int = 7) -> list:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        DATE(created_at) AS day,
                        COUNT(*) AS total,
                        COUNT(*) FILTER (WHERE status IN ('DELIVERED','OPENED','CLICKED','READ')) AS delivered,
                        COUNT(*) FILTER (WHERE status = 'FAILED') AS failed
                    FROM notification_logs
                    WHERE created_at >= NOW() - INTERVAL '1 day' * %(days)s
                    GROUP BY DATE(created_at)
                    ORDER BY day ASC
                """, {"days": days})
                rows = cur.fetchall()
                return [
                    {
                        "day": str(r["day"]),
                        "total": r["total"],
                        "delivered": r["delivered"],
                        "failed": r["failed"],
                    }
                    for r in rows
                ]

    @staticmethod
    def get_channel_performance() -> list:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        channel,
                        COUNT(*) AS total,
                        COUNT(*) FILTER (WHERE status IN ('DELIVERED','OPENED','CLICKED','READ')) AS delivered,
                        COUNT(*) FILTER (WHERE status = 'FAILED') AS failed,
                        COUNT(*) FILTER (WHERE status = 'BOUNCED') AS bounced
                    FROM notification_logs
                    GROUP BY channel
                    ORDER BY total DESC
                """)
                rows = cur.fetchall()
                return [
                    {
                        "channel": r["channel"],
                        "total": r["total"],
                        "delivered": r["delivered"],
                        "failed": r["failed"],
                        "bounced": r["bounced"],
                        "delivery_rate": round(r["delivered"] / r["total"] * 100, 1) if r["total"] > 0 else 0.0,
                    }
                    for r in rows
                ]

    @staticmethod
    def get_top_templates(limit: int = 5) -> list:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        nl.template_id,
                        COALESCE(t.nama_template, nl.template_id::text) AS nama_template,
                        t.kanal AS channel,
                        COUNT(*) AS total,
                        COUNT(*) FILTER (WHERE nl.status IN ('DELIVERED','OPENED','CLICKED','READ')) AS delivered
                    FROM notification_logs nl
                    LEFT JOIN bni_notification_templates t ON t.id = nl.template_id
                    WHERE nl.template_id IS NOT NULL
                    GROUP BY nl.template_id, t.nama_template, t.kanal
                    ORDER BY total DESC
                    LIMIT %(limit)s
                """, {"limit": limit})
                rows = cur.fetchall()
                return [
                    {
                        "template_id": str(r["template_id"]),
                        "nama_template": r["nama_template"],
                        "channel": r["channel"],
                        "total": r["total"],
                        "delivered": r["delivered"],
                        "delivery_rate": round(r["delivered"] / r["total"] * 100, 1) if r["total"] > 0 else 0.0,
                    }
                    for r in rows
                ]

    @staticmethod
    def get_status_distribution() -> list:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT status, COUNT(*) AS count
                    FROM notification_logs
                    GROUP BY status
                    ORDER BY count DESC
                """)
                rows = cur.fetchall()
                total = sum(r["count"] for r in rows)
                return [
                    {
                        "status": r["status"],
                        "count": r["count"],
                        "pct": round(r["count"] / total * 100, 1) if total > 0 else 0.0,
                    }
                    for r in rows
                ]
