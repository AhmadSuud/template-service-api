"""
Run once: python seed.py
Idempotent: skips existing records.
"""
from database import get_db_connection
from auth import hash_password

USERS = [
    {"email": "maker1@example.com", "username": "maker1", "password": "Password123!", "role": "maker"},
    {"email": "maker2@example.com", "username": "maker2", "password": "Password123!", "role": "maker"},
    {"email": "checker1@example.com", "username": "checker1", "password": "Password123!", "role": "checker"},
    {"email": "checker2@example.com", "username": "checker2", "password": "Password123!", "role": "checker"},
]

# Casbin policy rules (p = permission, g = role assignment)
CASBIN_RULES = [
    # Maker permissions
    ("p", "maker", "/api/v1/dashboard/stats", "GET"),
    ("p", "maker", "/api/v1/templates", "GET"),
    ("p", "maker", "/api/v1/templates", "POST"),
    ("p", "maker", "/api/v1/templates/*", "GET"),
    ("p", "maker", "/api/v1/templates/*", "PUT"),
    ("p", "maker", "/api/v1/templates/*", "DELETE"),
    ("p", "maker", "/api/v1/logs", "GET"),
    ("p", "maker", "/api/v1/preferences", "GET"),
    ("p", "maker", "/api/v1/preferences", "POST"),
    ("p", "maker", "/api/v1/preferences/*", "GET"),
    ("p", "maker", "/api/v1/preferences/*", "PUT"),
    ("p", "maker", "/api/v1/preferences/*", "DELETE"),
    ("p", "maker", "/api/v1/auth/me", "GET"),
    # Checker permissions — view only
    ("p", "checker", "/api/v1/dashboard/stats", "GET"),
    ("p", "checker", "/api/v1/templates", "GET"),
    ("p", "checker", "/api/v1/templates/*", "GET"),
    ("p", "checker", "/api/v1/logs", "GET"),
    ("p", "checker", "/api/v1/preferences", "GET"),
    ("p", "checker", "/api/v1/preferences/*", "GET"),
    ("p", "checker", "/api/v1/auth/me", "GET"),
]

ROLE_ASSIGNMENTS = [
    ("g", "maker1@example.com", "maker"),
    ("g", "maker2@example.com", "maker"),
    ("g", "checker1@example.com", "checker"),
    ("g", "checker2@example.com", "checker"),
]


def seed():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Seed users
            for u in USERS:
                cur.execute(
                    """INSERT INTO users (email, username, password_hash, role)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (email) DO NOTHING""",
                    (u["email"], u["username"], hash_password(u["password"]), u["role"])
                )
                print(f"  User: {u['email']} ({u['role']})")

            # Clear existing Casbin rules then re-insert (idempotent)
            cur.execute("DELETE FROM casbin_rule")
            for rule in CASBIN_RULES + ROLE_ASSIGNMENTS:
                ptype = rule[0]
                values = rule[1:]
                cols = ["ptype"] + [f"v{i}" for i in range(len(values))]
                placeholders = ", ".join(["%s"] * (len(values) + 1))
                cur.execute(
                    f"INSERT INTO casbin_rule ({', '.join(cols)}) VALUES ({placeholders})",
                    (ptype, *values)
                )

            conn.commit()
            print("Seed complete.")
    except Exception as e:
        conn.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    seed()
