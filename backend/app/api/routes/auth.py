from datetime import datetime, timezone
from typing import Annotated
import structlog
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from app.core.security import verify_password, get_password_hash, create_access_token, get_current_user, get_current_admin
from app.db.database import get_db_session
from app.models.database import User, AuditLog

logger = structlog.get_logger()
router = APIRouter()

class UserCreate(BaseModel):
    email: EmailStr; password: str; full_name: str; role: str = "analyst"

class UserResponse(BaseModel):
    id: str; email: str; full_name: str | None; role: str; is_active: bool; created_at: datetime
    class Config: from_attributes = True

class TokenResponse(BaseModel):
    access_token: str; token_type: str = "bearer"; user: UserResponse

@router.post("/login", response_model=TokenResponse)
async def login(request: Request, form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: AsyncSession = Depends(get_db_session)):
    result = await db.execute(select(User).where(User.email == form_data.username.lower()))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password", headers={"WWW-Authenticate": "Bearer"})
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Account disabled")
    user.last_login = datetime.now(timezone.utc)
    token = create_access_token(subject=user.email, role=user.role)
    db.add(AuditLog(actor_id=user.id, actor_type="user", action="login_success",
        resource_type="auth", details={"email": user.email}, framework="SOC2"))
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db_session), _: dict = Depends(get_current_admin)):
    existing = await db.execute(select(User).where(User.email == data.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=data.email.lower(), hashed_password=get_password_hash(data.password),
        full_name=data.full_name, role=data.role)
    db.add(user)
    await db.flush()
    return user

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db_session)):
    r = await db.execute(select(User).where(User.email == current_user["sub"]))
    user = r.scalar_one_or_none()
    if not user: raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/seed-admin")
async def seed_admin(db: AsyncSession = Depends(get_db_session)):
    r = await db.execute(select(User))
    if r.scalars().first():
        raise HTTPException(status_code=400, detail="Users already exist")
    db.add(User(email="admin@sentinel.ai", hashed_password=get_password_hash("sentinel123"),
        full_name="SENTINEL Administrator", role="admin"))
    db.add(User(email="analyst@sentinel.ai", hashed_password=get_password_hash("analyst123"),
        full_name="Demo Analyst", role="analyst"))
    return {"message": "Admin created", "email": "admin@sentinel.ai", "password": "sentinel123"}
