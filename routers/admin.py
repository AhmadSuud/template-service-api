from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from services.admin_service import AdminService
from casbin_enforcer import require_permission, reload_enforcer

router = APIRouter()

SELF_LOCKOUT_PATHS = ['/api/v1/admin', '/api/v1/admin/*']


class CreateUserBody(BaseModel):
    email: str
    username: str
    password: str
    role: str


class UpdateUserBody(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None
    username: Optional[str] = None


class CreateRoleBody(BaseModel):
    name: str


class PolicyBody(BaseModel):
    role: str
    path: str
    method: str


@router.get("/admin/users")
def list_users(_user=Depends(require_permission('/api/v1/admin/users', 'GET'))):
    try:
        return AdminService.list_users()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin/users", status_code=201)
def create_user(body: CreateUserBody, _user=Depends(require_permission('/api/v1/admin/users', 'POST'))):
    try:
        user = AdminService.create_user(body.email, body.username, body.password, body.role)
        reload_enforcer()
        return user
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/admin/users/{user_id}")
def update_user(user_id: str, body: UpdateUserBody, _user=Depends(require_permission('/api/v1/admin/users/*', 'PUT'))):
    try:
        user = AdminService.update_user(user_id, body.role, body.is_active, body.username)
        reload_enforcer()
        return user
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/admin/users/{user_id}", status_code=204)
def deactivate_user(user_id: str, _user=Depends(require_permission('/api/v1/admin/users/*', 'DELETE'))):
    try:
        AdminService.deactivate_user(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/roles")
def list_roles(_user=Depends(require_permission('/api/v1/admin/roles', 'GET'))):
    try:
        return AdminService.list_roles()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin/roles", status_code=201)
def create_role(body: CreateRoleBody, _user=Depends(require_permission('/api/v1/admin/roles', 'POST'))):
    try:
        return {"name": AdminService.create_role(body.name)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/admin/roles/{role_name}", status_code=204)
def delete_role(role_name: str, _user=Depends(require_permission('/api/v1/admin/roles/*', 'DELETE'))):
    try:
        AdminService.delete_role(role_name)
        reload_enforcer()
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/admin/policies")
def list_policies(_user=Depends(require_permission('/api/v1/admin/policies', 'GET'))):
    try:
        return AdminService.list_policies()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin/policies", status_code=201)
def add_policy(body: PolicyBody, current_user: dict = Depends(require_permission('/api/v1/admin/policies', 'POST'))):
    try:
        AdminService.add_policy(body.role, body.path, body.method)
        reload_enforcer()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/admin/policies")
def remove_policy(body: PolicyBody, current_user: dict = Depends(require_permission('/api/v1/admin/policies', 'DELETE'))):
    # Self-lockout guard: block removing admin access from the caller's own role
    if body.role == current_user['role'] and body.path in SELF_LOCKOUT_PATHS:
        raise HTTPException(
            status_code=403,
            detail="Cannot remove admin access from your own role"
        )
    try:
        AdminService.remove_policy(body.role, body.path, body.method)
        reload_enforcer()
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
