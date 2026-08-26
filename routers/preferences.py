from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from models.preference import PreferenceCreate, PreferenceUpdate
from services.preferences_service import PreferencesService
from casbin_enforcer import require_permission

router = APIRouter()


@router.get("/preferences")
def list_preferences(
    search: Optional[str] = Query(default=None),
    kanal: Optional[str] = Query(default=None),
    status: Optional[int] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    _user=Depends(require_permission('/api/v1/preferences', 'GET'))
):
    try:
        return PreferencesService.get_all(
            search=search, kanal=kanal, status=status,
            page=page, page_size=page_size
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# IMPORTANT: /preferences/segments must be declared BEFORE /preferences/{cif}
# to prevent FastAPI from matching "segments" as a cif path parameter.
@router.get("/preferences/segments")
def list_segments(
    _user=Depends(require_permission('/api/v1/preferences', 'GET'))
):
    try:
        return PreferencesService.get_segments()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preferences", status_code=201)
def create_preference(
    data: PreferenceCreate,
    _user=Depends(require_permission('/api/v1/preferences', 'POST'))
):
    try:
        return PreferencesService.create(data)
    except Exception as e:
        if 'duplicate key' in str(e).lower():
            raise HTTPException(status_code=409, detail=f"CIF {data.cif} already exists")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/preferences/{cif}")
def get_preference(
    cif: str,
    _user=Depends(require_permission('/api/v1/preferences', 'GET'))
):
    row = PreferencesService.get_by_cif(cif)
    if not row:
        raise HTTPException(status_code=404, detail="Preference not found")
    return row


@router.put("/preferences/{cif}")
def update_preference(
    cif: str,
    data: PreferenceUpdate,
    _user=Depends(require_permission('/api/v1/preferences', 'PUT'))
):
    try:
        row = PreferencesService.update(cif, data)
        if not row:
            raise HTTPException(status_code=404, detail="Preference not found")
        return row
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/preferences/{cif}")
def delete_preference(
    cif: str,
    _user=Depends(require_permission('/api/v1/preferences', 'DELETE'))
):
    try:
        deleted = PreferencesService.delete(cif)
        if not deleted:
            raise HTTPException(status_code=404, detail="Preference not found")
        return {"message": "Deleted successfully", "cif": cif}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
