from fastapi import APIRouter, HTTPException, Depends
from models.worker import WorkerCreate, WorkerUpdate, WorkerTopicsUpdate
from services.worker_service import WorkerService
from casbin_enforcer import require_permission

router = APIRouter()

VALID_WORKER_TYPES = {'etl', 'broadcast'}


@router.get("/workers")
def list_workers(
    _user=Depends(require_permission('/api/v1/workers', 'GET'))
):
    try:
        return WorkerService.list_workers()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workers/{worker_id}")
def get_worker(
    worker_id: str,
    _user=Depends(require_permission('/api/v1/workers/*', 'GET'))
):
    worker = WorkerService.get_worker(worker_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    return worker


@router.post("/workers", status_code=201)
def create_worker(
    data: WorkerCreate,
    _user=Depends(require_permission('/api/v1/workers', 'POST'))
):
    if data.worker_type not in VALID_WORKER_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"worker_type must be one of: {', '.join(VALID_WORKER_TYPES)}"
        )
    try:
        return WorkerService.create_worker(data)
    except Exception as e:
        if 'unique' in str(e).lower():
            raise HTTPException(status_code=409, detail=f"Worker '{data.name}' already exists")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/workers/{worker_id}")
def update_worker(
    worker_id: str,
    data: WorkerUpdate,
    _user=Depends(require_permission('/api/v1/workers/*', 'PUT'))
):
    if data.worker_type and data.worker_type not in VALID_WORKER_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"worker_type must be one of: {', '.join(VALID_WORKER_TYPES)}"
        )
    try:
        worker = WorkerService.update_worker(worker_id, data)
    except Exception as e:
        if 'unique' in str(e).lower():
            raise HTTPException(status_code=409, detail="Worker name already exists")
        raise HTTPException(status_code=500, detail=str(e))
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    return worker


@router.put("/workers/{worker_id}/topics")
def update_worker_topics(
    worker_id: str,
    data: WorkerTopicsUpdate,
    _user=Depends(require_permission('/api/v1/workers/*', 'PUT'))
):
    try:
        worker = WorkerService.update_worker_topics(worker_id, data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    return worker


@router.post("/workers/{worker_id}/restart")
def restart_worker(
    worker_id: str,
    _user=Depends(require_permission('/api/v1/workers/*', 'POST'))
):
    try:
        WorkerService.restart_worker(worker_id)
        return {"restarted": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/workers/{worker_id}", status_code=204)
def delete_worker(
    worker_id: str,
    _user=Depends(require_permission('/api/v1/workers/*', 'DELETE'))
):
    deleted = WorkerService.delete_worker(worker_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Worker not found")
