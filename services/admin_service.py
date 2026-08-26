from database import get_db_connection
from auth import hash_password
import uuid

SYSTEM_ROLES = {'maker', 'checker', 'superadmin'}


class AdminService:

    # ── Users ──────────────────────────────────────────────────────────────────

    @staticmethod
    def list_users() -> list:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id::text, email, username, role, is_active, created_at "
                    "FROM users ORDER BY created_at ASC"
                )
                return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def create_user(email: str, username: str, password: str, role: str) -> dict:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                uid = str(uuid.uuid4())
                cur.execute(
                    "INSERT INTO users (id, email, username, password_hash, role) "
                    "VALUES (%s, %s, %s, %s, %s) RETURNING id::text, email, username, role, is_active",
                    (uid, email, username, hash_password(password), role)
                )
                row = cur.fetchone()
                cur.execute(
                    "INSERT INTO casbin_rule (ptype, v0, v1) VALUES ('g', %s, %s) "
                    "ON CONFLICT DO NOTHING",
                    (email, role)
                )
                conn.commit()
                return dict(row)

    @staticmethod
    def update_user(user_id: str, role: str | None, is_active: bool | None, username: str | None) -> dict:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT email, role FROM users WHERE id = %s::uuid", (user_id,))
                existing = cur.fetchone()
                if not existing:
                    raise ValueError("User not found")

                sets = []
                vals = []
                if role is not None:
                    sets.append("role = %s")
                    vals.append(role)
                if is_active is not None:
                    sets.append("is_active = %s")
                    vals.append(is_active)
                if username is not None:
                    sets.append("username = %s")
                    vals.append(username)

                if sets:
                    vals.append(user_id)
                    cur.execute(
                        f"UPDATE users SET {', '.join(sets)} WHERE id = %s::uuid "
                        "RETURNING id::text, email, username, role, is_active",
                        vals
                    )
                    row = cur.fetchone()

                    if role is not None:
                        cur.execute(
                            "DELETE FROM casbin_rule WHERE ptype='g' AND v0=%s",
                            (existing['email'],)
                        )
                        cur.execute(
                            "INSERT INTO casbin_rule (ptype, v0, v1) VALUES ('g', %s, %s)",
                            (existing['email'], role)
                        )

                    conn.commit()
                    return dict(row)

                cur.execute(
                    "SELECT id::text, email, username, role, is_active FROM users WHERE id = %s::uuid",
                    (user_id,)
                )
                return dict(cur.fetchone())

    @staticmethod
    def deactivate_user(user_id: str) -> None:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET is_active = false WHERE id = %s::uuid",
                    (user_id,)
                )
                conn.commit()

    # ── Roles ─────────────────────────────────────────────────────────────────

    @staticmethod
    def list_roles() -> list[str]:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT DISTINCT v0 FROM casbin_rule WHERE ptype='p' "
                    "UNION SELECT DISTINCT role FROM users WHERE role IS NOT NULL "
                    "ORDER BY 1"
                )
                return [r['v0'] for r in cur.fetchall()]

    @staticmethod
    def create_role(name: str) -> str:
        # Roles exist as policy subjects — no separate table needed.
        # Actual permissions are added separately via add_policy.
        return name

    @staticmethod
    def delete_role(name: str) -> None:
        if name in SYSTEM_ROLES:
            raise ValueError(f"Cannot delete system role '{name}'")
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) AS cnt FROM users WHERE role=%s AND is_active=true",
                    (name,)
                )
                row = cur.fetchone()
                if row['cnt'] > 0:
                    raise ValueError(f"Role '{name}' still has {row['cnt']} active user(s)")
                cur.execute("DELETE FROM casbin_rule WHERE ptype='p' AND v0=%s", (name,))
                cur.execute("DELETE FROM casbin_rule WHERE ptype='g' AND v1=%s", (name,))
                conn.commit()

    # ── Policies ──────────────────────────────────────────────────────────────

    @staticmethod
    def list_policies() -> list[dict]:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT v0 AS role, v1 AS path, v2 AS method "
                    "FROM casbin_rule WHERE ptype='p' ORDER BY v0, v1, v2"
                )
                return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def add_policy(role: str, path: str, method: str) -> None:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO casbin_rule (ptype, v0, v1, v2) VALUES ('p', %s, %s, %s) "
                    "ON CONFLICT DO NOTHING",
                    (role, path, method)
                )
                conn.commit()

    @staticmethod
    def remove_policy(role: str, path: str, method: str) -> None:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM casbin_rule WHERE ptype='p' AND v0=%s AND v1=%s AND v2=%s",
                    (role, path, method)
                )
                conn.commit()
