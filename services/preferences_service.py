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
                       np.kode_segmen, np.segment_id,
                       bt.nama_template as segment_name
                FROM nasabah_preferences np
                LEFT JOIN bni_notification_templates bt ON bt.id = np.segment_id
                {where}
                ORDER BY np.cif
                LIMIT %s OFFSET %s
            """, params + [page_size, offset])

            rows = cursor.fetchall()
            data = []
            for row in rows:
                d = dict(row)
                if d.get('segment_id') is not None:
                    d['segment_id'] = str(d['segment_id'])
                data.append(d)

            return {'data': data, 'total': total, 'page': page, 'page_size': page_size}
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_by_cif(cif: str) -> dict | None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT np.*, bt.nama_template as segment_name
                FROM nasabah_preferences np
                LEFT JOIN bni_notification_templates bt ON bt.id = np.segment_id
                WHERE np.cif = %s
            """, (cif,))
            row = cursor.fetchone()
            if not row:
                return None
            d = dict(row)
            if d.get('segment_id') is not None:
                d['segment_id'] = str(d['segment_id'])
            return d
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
                    (cif, acct_no, no_hp, email, kanal_preferensi, status_langganan, kode_segmen, segment_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                data.cif, data.acct_no, data.no_hp, data.email,
                data.kanal_preferensi, data.status_langganan,
                data.kode_segmen, str(data.segment_id) if data.segment_id else None,
            ))
            row = cursor.fetchone()
            conn.commit()
            d = dict(row)
            if d.get('segment_id') is not None:
                d['segment_id'] = str(d['segment_id'])
            return d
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
                    kode_segmen = %s, segment_id = %s
                WHERE cif = %s
                RETURNING *
            """, (
                data.acct_no, data.no_hp, data.email,
                data.kanal_preferensi, data.status_langganan,
                data.kode_segmen, str(data.segment_id) if data.segment_id else None,
                cif,
            ))
            row = cursor.fetchone()
            conn.commit()
            if not row:
                return None
            d = dict(row)
            if d.get('segment_id') is not None:
                d['segment_id'] = str(d['segment_id'])
            return d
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
        """List bni_notification_templates for segment_id dropdown."""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT id, nama_template, kanal, kode_segmen
                FROM bni_notification_templates
                WHERE is_active = true
                ORDER BY nama_template
            """)
            rows = cursor.fetchall()
            return [
                {**dict(r), 'id': str(r['id'])}
                for r in rows
            ]
        finally:
            cursor.close()
            conn.close()
