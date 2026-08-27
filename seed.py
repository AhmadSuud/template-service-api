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
    {"email": "superadmin@bni.co.id", "username": "superadmin", "password": "superadmin123", "role": "superadmin"},
]

# Casbin policy rules (p = permission, g = role assignment)
CASBIN_RULES = [
    # Maker permissions
    ("p", "maker", "/api/v1/dashboard/stats", "GET"),
    ("p", "maker", "/api/v1/dashboard/overview", "GET"),
    ("p", "maker", "/api/v1/dashboard/trend", "GET"),
    ("p", "maker", "/api/v1/dashboard/channel-performance", "GET"),
    ("p", "maker", "/api/v1/dashboard/top-templates", "GET"),
    ("p", "maker", "/api/v1/dashboard/status-distribution", "GET"),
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
    ("p", "checker", "/api/v1/dashboard/overview", "GET"),
    ("p", "checker", "/api/v1/dashboard/trend", "GET"),
    ("p", "checker", "/api/v1/dashboard/channel-performance", "GET"),
    ("p", "checker", "/api/v1/dashboard/top-templates", "GET"),
    ("p", "checker", "/api/v1/dashboard/status-distribution", "GET"),
    ("p", "checker", "/api/v1/templates", "GET"),
    ("p", "checker", "/api/v1/templates/*", "GET"),
    ("p", "checker", "/api/v1/logs", "GET"),
    ("p", "checker", "/api/v1/preferences", "GET"),
    ("p", "checker", "/api/v1/preferences/*", "GET"),
    ("p", "checker", "/api/v1/auth/me", "GET"),
    # Delivery rate limits
    ("p", "maker", "/api/v1/delivery/rate-limits", "GET"),
    ("p", "maker", "/api/v1/delivery/rate-limits/*", "GET"),
    ("p", "maker", "/api/v1/delivery/rate-limits/*", "PUT"),
    ("p", "checker", "/api/v1/delivery/rate-limits", "GET"),
    ("p", "checker", "/api/v1/delivery/rate-limits/*", "GET"),
    # Delivery retry configs
    ("p", "maker", "/api/v1/delivery/retry-configs", "GET"),
    ("p", "maker", "/api/v1/delivery/retry-configs/*", "GET"),
    ("p", "maker", "/api/v1/delivery/retry-configs/*", "PUT"),
    ("p", "checker", "/api/v1/delivery/retry-configs", "GET"),
    ("p", "checker", "/api/v1/delivery/retry-configs/*", "GET"),
    # Delivery channel configs
    ("p", "maker", "/api/v1/delivery/channel-configs", "GET"),
    ("p", "maker", "/api/v1/delivery/channel-configs/*", "GET"),
    ("p", "maker", "/api/v1/delivery/channel-configs/*", "PUT"),
    ("p", "checker", "/api/v1/delivery/channel-configs", "GET"),
    ("p", "checker", "/api/v1/delivery/channel-configs/*", "GET"),
    # Delivery accounts
    ("p", "maker", "/api/v1/delivery/accounts", "GET"),
    ("p", "maker", "/api/v1/delivery/accounts", "POST"),
    ("p", "maker", "/api/v1/delivery/accounts/*", "GET"),
    ("p", "maker", "/api/v1/delivery/accounts/*", "PUT"),
    ("p", "maker", "/api/v1/delivery/accounts/*", "DELETE"),
    ("p", "checker", "/api/v1/delivery/accounts", "GET"),
    ("p", "checker", "/api/v1/delivery/accounts/*", "GET"),
    # Kafka data source
    ("p", "maker", "/api/v1/kafka/brokers", "GET"),
    ("p", "maker", "/api/v1/kafka/brokers/*", "GET"),
    ("p", "maker", "/api/v1/kafka/topics/messages", "GET"),
    ("p", "checker", "/api/v1/kafka/brokers", "GET"),
    ("p", "checker", "/api/v1/kafka/brokers/*", "GET"),
    ("p", "checker", "/api/v1/kafka/topics/messages", "GET"),
    # Superadmin — dashboard view (so dashboard loads after login)
    ("p", "superadmin", "/api/v1/dashboard/stats", "GET"),
    ("p", "superadmin", "/api/v1/dashboard/overview", "GET"),
    ("p", "superadmin", "/api/v1/dashboard/trend", "GET"),
    ("p", "superadmin", "/api/v1/dashboard/channel-performance", "GET"),
    ("p", "superadmin", "/api/v1/dashboard/top-templates", "GET"),
    ("p", "superadmin", "/api/v1/dashboard/status-distribution", "GET"),
    # Superadmin — User & Role Management (superadmin only, NOT maker)
    ("p", "superadmin", "/api/v1/admin/users", "GET"),
    ("p", "superadmin", "/api/v1/admin/users", "POST"),
    ("p", "superadmin", "/api/v1/admin/users/*", "GET"),
    ("p", "superadmin", "/api/v1/admin/users/*", "PUT"),
    ("p", "superadmin", "/api/v1/admin/users/*", "DELETE"),
    ("p", "superadmin", "/api/v1/admin/roles", "GET"),
    ("p", "superadmin", "/api/v1/admin/roles", "POST"),
    ("p", "superadmin", "/api/v1/admin/roles/*", "DELETE"),
    ("p", "superadmin", "/api/v1/admin/policies", "GET"),
    ("p", "superadmin", "/api/v1/admin/policies", "POST"),
    ("p", "superadmin", "/api/v1/admin/policies", "DELETE"),
    ("p", "superadmin", "/api/v1/auth/me", "GET"),
    # Workers — read for all roles (Data Source UX bridge)
    ("p", "maker",      "/api/v1/workers", "GET"),
    ("p", "checker",    "/api/v1/workers", "GET"),
    ("p", "superadmin", "/api/v1/workers", "GET"),
    # Workers — write for superadmin only
    ("p", "superadmin", "/api/v1/workers", "POST"),
    ("p", "superadmin", "/api/v1/workers/*", "GET"),
    ("p", "superadmin", "/api/v1/workers/*", "PUT"),
    ("p", "superadmin", "/api/v1/workers/*", "DELETE"),
    ("p", "superadmin", "/api/v1/workers/*", "POST"),
    # Superadmin — Kafka access (needed for Worker topic picker and Data Source page)
    ("p", "superadmin", "/api/v1/kafka/brokers",   "GET"),
    ("p", "superadmin", "/api/v1/kafka/brokers/*",  "GET"),
    ("p", "superadmin", "/api/v1/kafka/topics/messages", "GET"),
]

ROLE_ASSIGNMENTS = [
    ("g", "maker1@example.com", "maker"),
    ("g", "maker2@example.com", "maker"),
    ("g", "checker1@example.com", "checker"),
    ("g", "checker2@example.com", "checker"),
    ("g", "superadmin@bni.co.id", "superadmin"),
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
