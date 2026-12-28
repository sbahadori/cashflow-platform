from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, Cookie
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import User, UserSession
from app.services.auth_service import (
    create_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

class LoginInput(BaseModel):
    username: str
    password: str

def get_current_user(
    cashflow_session: str | None = Cookie(
        default=None,
        alias=settings.SESSION_COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
) -> User:
    if not cashflow_session:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    token_hash = hash_session_token(cashflow_session)

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.utcnow(),
        )
    )

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Session expired or invalid",
        )

    user = db.get(User, session.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User is inactive",
        )

    return user

@router.post("/login")
def login(
    payload: LoginInput,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.username == payload.username)
    )

    if (
        not user
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    token = create_session_token()
    now = datetime.utcnow()
    expires_at = now + timedelta(hours=settings.SESSION_TTL_HOURS)

    session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        created_at=now,
        expires_at=expires_at,
    )

    db.add(session)
    db.commit()

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.SESSION_TTL_HOURS * 3600,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        path="/",
    )

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "expires_at": expires_at.isoformat(),
    }

@router.post("/logout")
def logout(
    response: Response,
    user: User = Depends(get_current_user),
    cashflow_session: str | None = Cookie(
        default=None,
        alias=settings.SESSION_COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
):
    if cashflow_session:
        token_hash = hash_session_token(cashflow_session)

        session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == token_hash,
                UserSession.user_id == user.id,
            )
        )

        if session and session.revoked_at is None:
            session.revoked_at = datetime.utcnow()
            db.commit()

    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
    )

    return {"message": "Logged out successfully"}

@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
    }

from typing import Literal
from pydantic import Field

class CreateUserInput(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=12)
    role: Literal["admin", "user"] = "user"

class ChangeRoleInput(BaseModel):
    role: Literal["admin", "user"]

def get_admin_user(
    user: User = Depends(get_current_user),
) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin privileges required",
        )
    return user

def has_other_active_admin(db: Session, current_user_id: int) -> bool:
    admins = db.scalars(
        select(User).where(
            User.role == "admin",
            User.is_active.is_(True),
            User.id != current_user_id,
        )
    ).all()

    return len(admins) > 0

@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    users = db.scalars(
        select(User).order_by(User.id)
    ).all()

    return [
        {
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
        }
        for user in users
    ]

@router.post("/users", status_code=201)
def create_user(
    payload: CreateUserInput,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    username = payload.username.strip()

    if not username:
        raise HTTPException(
            status_code=400,
            detail="Username cannot be empty",
        )

    existing = db.scalar(
        select(User).where(User.username == username)
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Username already exists",
        )

    user = User(
        username=username,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
    }

@router.put("/users/{user_id}/role")
def change_user_role(
    user_id: int,
    payload: ChangeRoleInput,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    if (
        user.role == "admin"
        and user.is_active
        and payload.role != "admin"
        and not has_other_active_admin(db, user.id)
    ):
        raise HTTPException(
            status_code=400,
            detail="Cannot demote the last active admin",
        )

    user.role = payload.role
    db.commit()

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
    }

@router.put("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    if user.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account",
        )

    if (
        user.role == "admin"
        and user.is_active
        and not has_other_active_admin(db, user.id)
    ):
        raise HTTPException(
            status_code=400,
            detail="Cannot deactivate the last active admin",
        )

    user.is_active = False

    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
    ).all()

    now = datetime.utcnow()

    for session in sessions:
        session.revoked_at = now

    db.commit()

    return {
        "id": user.id,
        "username": user.username,
        "is_active": False,
        "revoked_sessions": len(sessions),
    }


