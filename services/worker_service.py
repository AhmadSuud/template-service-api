from database import get_db_connection
from models.worker import WorkerCreate, WorkerUpdate, WorkerTopicsUpdate
from services.portainer_service import PortainerService


def _row_to_dict(row) -> dict:
    d = dict(row)
    d['id'] = str(d['id'])
    return d


WORKER_COLS = (
    "id, name, worker_type, topics, description, "
    "portainer_endpoint_id, portainer_container_ids, created_at, updated_at"
)


class WorkerService:

    @staticmethod
    def list_workers() -> list[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"SELECT {WORKER_COLS} FROM worker_configs ORDER BY name")
            return [_row_to_dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def get_worker(worker_id: str) -> dict | None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"SELECT {WORKER_COLS} FROM worker_configs WHERE id = %s",
                (worker_id,)
            )
            row = cursor.fetchone()
            return _row_to_dict(row) if row else None
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_worker(data: WorkerCreate) -> dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"""
                INSERT INTO worker_configs
                    (name, worker_type, topics, description,
                     portainer_endpoint_id, portainer_container_ids)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING {WORKER_COLS}
            """, (
                data.name, data.worker_type, data.topics, data.description,
                data.portainer_endpoint_id, data.portainer_container_ids,
            ))
            row = cursor.fetchone()
            conn.commit()
            return _row_to_dict(row)
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_worker(worker_id: str, data: WorkerUpdate) -> dict | None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"""
                UPDATE worker_configs SET
                    name                    = COALESCE(%s, name),
                    worker_type             = COALESCE(%s, worker_type),
                    description             = COALESCE(%s, description),
                    portainer_endpoint_id   = COALESCE(%s, portainer_endpoint_id),
                    portainer_container_ids = COALESCE(%s, portainer_container_ids),
                    updated_at              = now()
                WHERE id = %s
                RETURNING {WORKER_COLS}
            """, (
                data.name, data.worker_type, data.description,
                data.portainer_endpoint_id, data.portainer_container_ids,
                worker_id,
            ))
            row = cursor.fetchone()
            conn.commit()
            return _row_to_dict(row) if row else None
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_worker_topics(worker_id: str, data: WorkerTopicsUpdate) -> dict | None:
        """Update topics array in DB, then restart via Portainer if container is configured."""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"""
                UPDATE worker_configs
                SET topics = %s, updated_at = now()
                WHERE id = %s
                RETURNING {WORKER_COLS}
            """, (data.topics, worker_id))
            row = cursor.fetchone()
            if not row:
                conn.rollback()
                return None
            conn.commit()
            updated = _row_to_dict(row)
            # Restart ALL registered container instances when topics change
            endpoint_id = updated.get('portainer_endpoint_id')
            container_ids = updated.get('portainer_container_ids') or []
            if endpoint_id and container_ids:
                for container_id in container_ids:
                    PortainerService.restart_container(endpoint_id, container_id)
            return updated
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def restart_worker(worker_id: str) -> None:
        """Manual restart — reads portainer config from DB then calls Portainer."""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT portainer_endpoint_id, portainer_container_ids "
                "FROM worker_configs WHERE id = %s",
                (worker_id,)
            )
            row = cursor.fetchone()
            if not row:
                raise Exception("Worker not found")
            endpoint_id = row['portainer_endpoint_id']
            container_ids = row['portainer_container_ids'] or []
            if not endpoint_id or not container_ids:
                raise Exception("Worker has no Portainer container configured")
            for container_id in container_ids:
                PortainerService.restart_container(endpoint_id, container_id)
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def delete_worker(worker_id: str) -> bool:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "DELETE FROM worker_configs WHERE id = %s RETURNING id",
                (worker_id,)
            )
            deleted = cursor.fetchone() is not None
            conn.commit()
            return deleted
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
