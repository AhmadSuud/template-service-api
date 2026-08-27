from pydantic import BaseModel
from typing import Literal, Optional

WorkerType = Literal['etl', 'broadcast']


class WorkerCreate(BaseModel):
    name: str
    worker_type: WorkerType
    topics: list[str] = []
    description: Optional[str] = None
    portainer_endpoint_id: Optional[int] = None
    portainer_container_ids: list[str] = []


class WorkerUpdate(BaseModel):
    name: Optional[str] = None
    worker_type: Optional[WorkerType] = None
    description: Optional[str] = None
    portainer_endpoint_id: Optional[int] = None
    portainer_container_ids: Optional[list[str]] = None


class WorkerTopicsUpdate(BaseModel):
    topics: list[str]
