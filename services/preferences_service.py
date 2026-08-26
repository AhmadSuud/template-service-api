from database import get_db_connection
from models.preference import PreferenceCreate, PreferenceUpdate


class PreferencesService:
    @staticmethod
    def get_all(
        search: str | None = None,
        kanal: str | None = None,
        status: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            conditions: list[str] = []
            params: list = []

            if search:
                conditions.append("(np.cif ILIKE %s OR np.email ILIKE %s OR np.no_hp ILIKE %s)")
                params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
            if kanal:
                conditions.append("np.kanal_preferensi = %s")
                params.append(kanal)
            if status is not None:
                conditions.append("np.status_langganan = %s")
                params.append(status)

            where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            cursor.execute(f"SELECT COUNT(*) FROM nasabah_preferences np {where}", params)
            total = int(cursor.fetchone()['count'])

            offset = (page - 1) * page_size
            cursor.execute(f"""
                SELECT np.cif, np.acct_no, np.no_hp, np.email,
                       np.kanal_preferensi, np.status_langganan,
                       np.kode_segmen,
                       bt.nama_template as segment_name
                FROM nasabah_preferences np
                LEFT JOIN bni_notification_templates bt ON bt.kode_segmen = np.kode_segmen
                {where}
                ORDER BY np.cif
                LIMIT %s OFFSET %s
            """, params + [page_size, offset])

            rows = cursor.fetchall()
            return {'data': [dict(r) for r in rows], 'total': total, 'page': page, 'page_size': page_size}
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_by_cif(cif: str) -> dict | None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT np.cif, np.acct_no, np.no_hp, np.email,
                       np.kanal_preferensi, np.status_langganan,
                       np.kode_segmen,
                       bt.nama_template as segment_name
                FROM nasabah_preferences np
                LEFT JOIN bni_notification_templates bt ON bt.kode_segmen = np.kode_segmen
                WHERE np.cif = %s
            """, (cif,))
            row = cursor.fetchone()
            if not row:
                return None
            return dict(row)
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create(data: PreferenceCreate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO nasabah_preferences
                    (cif, acct_no, no_hp, email, kanal_preferensi, status_langganan, kode_segmen)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                data.cif, data.acct_no, data.no_hp, data.email,
                data.kanal_preferensi, data.status_langganan,
                data.kode_segmen,
            ))
            row = cursor.fetchone()
            conn.commit()
            return dict(row)
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update(cif: str, data: PreferenceUpdate) -> dict | None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE nasabah_preferences SET
                    acct_no = %s, no_hp = %s, email = %s,
                    kanal_preferensi = %s, status_langganan = %s,
                    kode_segmen = %s
                WHERE cif = %s
                RETURNING *
            """, (
                data.acct_no, data.no_hp, data.email,
                data.kanal_preferensi, data.status_langganan,
                data.kode_segmen,
                cif,
            ))
            row = cursor.fetchone()
            conn.commit()
            if not row:
                return None
            return dict(row)
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def delete(cif: str) -> bool:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM nasabah_preferences WHERE cif = %s", (cif,))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_segments() -> list[dict]:
        """List active bni_notification_templates for kode_segmen selection."""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT kode_segmen, nama_template, kanal
                FROM bni_notification_templates
                WHERE is_active = true AND kode_segmen IS NOT NULL
                ORDER BY nama_template
            """)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()
