from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from auth import verify_password, create_access_token, get_user_by_email, get_current_user
from models.user import Token, UserPublic
from fastapi import Depends
import uuid

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/auth/login", response_model=Token)
def login(body: LoginRequest):
    user = get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    token = create_access_token({"sub": user["email"]})
    return Token(
        access_token=token,
        user=UserPublic(
            id=uuid.UUID(user["id"]),
            email=user["email"],
            username=user["username"],
            role=user["role"],
            is_active=user["is_active"],
        ),
    )


@router.get("/auth/me", response_model=UserPublic)
def me(current_user: dict = Depends(get_current_user)):
    return UserPublic(
        id=uuid.UUID(current_user["id"]),
        email=current_user["email"],
        username=current_user["username"],
        role=current_user["role"],
        is_active=current_user["is_active"],
    )
