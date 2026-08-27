import json
from database import get_db_connection
from models.delivery import RateLimitUpdate, RetryConfigUpdate, ChannelConfigUpdate, ChannelAccountCreate, ChannelAccountUpdate


def _account_row(row: dict) -> dict:
    d = dict(row)
    d['id'] = str(d['id'])
    return d


class DeliveryService:

    # ── Rate Limits ───────────────────────────────────────────────────────────

    @staticmethod
    def get_rate_limits() -> list[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT channel, is_enabled, max_requests, window_unit, queue_behavior, throttle_ms, updated_at "
                "FROM rate_limit_config ORDER BY channel"
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def upsert_rate_limit(channel: str, data: RateLimitUpdate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO rate_limit_config
                    (channel, is_enabled, max_requests, window_unit, queue_behavior, throttle_ms)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (channel) DO UPDATE SET
                    is_enabled     = EXCLUDED.is_enabled,
                    max_requests   = EXCLUDED.max_requests,
                    window_unit    = EXCLUDED.window_unit,
                    queue_behavior = EXCLUDED.queue_behavior,
                    throttle_ms    = EXCLUDED.throttle_ms,
                    updated_at     = now()
                RETURNING *
            """, (
                channel,
                data.is_enabled,
                data.max_requests,
                data.window_unit,
                data.queue_behavior,
                data.throttle_ms,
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

    # ── Retry Configs ─────────────────────────────────────────────────────────

    @staticmethod
    def get_retry_configs() -> list[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id, name, description, max_retries, initial_delay_seconds, final_action, enabled, created_at, updated_at "
                "FROM delivery_retry_configs "
                "WHERE name IN ('whatsapp', 'sms', 'email') "
                "ORDER BY name"
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def upsert_retry_config(channel: str, data: RetryConfigUpdate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO delivery_retry_configs
                    (name, description, max_retries, initial_delay_seconds, final_action, enabled)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET
                    max_retries            = EXCLUDED.max_retries,
                    initial_delay_seconds  = EXCLUDED.initial_delay_seconds,
                    final_action           = EXCLUDED.final_action,
                    enabled                = EXCLUDED.enabled,
                    updated_at             = now()
                RETURNING id, name, description, max_retries, initial_delay_seconds, final_action, enabled, created_at, updated_at
            """, (
                channel,
                f'Retry config for {channel.capitalize()} channel',
                data.max_retries,
                data.initial_delay_seconds,
                data.final_action,
                data.enabled,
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

    # ── Channel Configs ───────────────────────────────────────────────────────

    @staticmethod
    def get_channel_configs() -> list[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT channel, enabled, capabilities, updated_at "
                "FROM channel_configs ORDER BY channel"
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def upsert_channel_config(channel: str, data: ChannelConfigUpdate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            caps_json = json.dumps([cap.dict() for cap in data.capabilities])
            cursor.execute("""
                INSERT INTO channel_configs (channel, enabled, capabilities)
                VALUES (%s, %s, %s::jsonb)
                ON CONFLICT (channel) DO UPDATE SET
                    enabled      = EXCLUDED.enabled,
                    capabilities = EXCLUDED.capabilities,
                    updated_at   = now()
                RETURNING *
            """, (channel, data.enabled, caps_json))
            row = cursor.fetchone()
            conn.commit()
            return dict(row)
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    # ── Channel Accounts ──────────────────────────────────────────────────────

    @staticmethod
    def get_accounts(channel: str | None = None) -> list[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            if channel:
                cursor.execute(
                    "SELECT id, channel, name, is_default, enabled, config, created_at, updated_at "
                    "FROM channel_accounts WHERE channel = %s ORDER BY name",
                    (channel,)
                )
            else:
                cursor.execute(
                    "SELECT id, channel, name, is_default, enabled, config, created_at, updated_at "
                    "FROM channel_accounts ORDER BY channel, name"
                )
            return [_account_row(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_account(data: ChannelAccountCreate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            if data.is_default:
                cursor.execute(
                    "UPDATE channel_accounts SET is_default = false WHERE channel = %s",
                    (data.channel,)
                )
            cursor.execute("""
                INSERT INTO channel_accounts (channel, name, is_default, enabled, config)
                VALUES (%s, %s, %s, %s, %s::jsonb)
                RETURNING id, channel, name, is_default, enabled, config, created_at, updated_at
            """, (
                data.channel,
                data.name,
                data.is_default,
                data.enabled,
                json.dumps(data.config),
            ))
            row = cursor.fetchone()
            conn.commit()
            return _account_row(row)
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_account(account_id: str, data: ChannelAccountUpdate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            # Fetch channel first for is_default handling
            cursor.execute("SELECT channel FROM channel_accounts WHERE id = %s", (account_id,))
            row = cursor.fetchone()
            if not row:
                return None
            channel = row['channel']

            if data.is_default:
                cursor.execute(
                    "UPDATE channel_accounts SET is_default = false WHERE channel = %s AND id != %s",
                    (channel, account_id)
                )
            cursor.execute("""
                UPDATE channel_accounts
                SET name = %s, is_default = %s, enabled = %s, config = %s::jsonb, updated_at = now()
                WHERE id = %s
                RETURNING id, channel, name, is_default, enabled, config, created_at, updated_at
            """, (
                data.name,
                data.is_default,
                data.enabled,
                json.dumps(data.config),
                account_id,
            ))
            row = cursor.fetchone()
            conn.commit()
            return _account_row(row) if row else None
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def delete_account(account_id: str) -> bool:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM channel_accounts WHERE id = %s RETURNING id", (account_id,))
            deleted = cursor.fetchone() is not None
            conn.commit()
            return deleted
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
