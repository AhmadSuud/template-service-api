import casbin
import casbin.persist
from fastapi import Depends, HTTPException, status
from database import get_db_connection
from auth import get_current_user
import os

_enforcer: casbin.Enforcer = None


class Psycopg2Adapter(casbin.persist.Adapter):
    def load_policy(self, model):
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT ptype, v0, v1, v2, v3, v4, v5 FROM casbin_rule"
                )
                for row in cur.fetchall():
                    parts = [row['ptype']] + [
                        row[k] for k in ('v0','v1','v2','v3','v4','v5')
                        if row.get(k)
                    ]
                    line = ', '.join(parts)
                    casbin.persist.load_policy_line(line, model)
        finally:
            conn.close()

    def save_policy(self, model): pass
    def add_policy(self, sec, ptype, rule): pass
    def remove_policy(self, sec, ptype, rule): pass
    def remove_filtered_policy(self, sec, ptype, field_index, *field_values): pass


def get_enforcer() -> casbin.Enforcer:
    global _enforcer
    if _enforcer is None:
        model_path = os.path.join(os.path.dirname(__file__), 'casbin_model.conf')
        _enforcer = casbin.Enforcer(model_path, Psycopg2Adapter())
    return _enforcer


def reload_enforcer() -> casbin.Enforcer:
    global _enforcer
    _enforcer = None
    return get_enforcer()


def require_permission(obj: str, act: str):
    """
    FastAPI dependency factory.
    Usage: Depends(require_permission('/api/v1/templates', 'POST'))
    """
    def dependency(current_user: dict = Depends(get_current_user)):
        enforcer = get_enforcer()
        allowed = enforcer.enforce(current_user['email'], obj, act)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user['role']}' is not allowed to {act} {obj}"
            )
        return current_user
    return dependency
