"""认证接口。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.db_models import User
from app.models.schemas import ApiResponse, LoginRequest
from app.utils.auth import create_access_token, verify_password

router = APIRouter(prefix="/api/v1/admin/auth", tags=["auth"])


@router.post("/login", response_model=ApiResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.username == req.username))
    if user is None or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已停用")
    token = create_access_token(user.id, user.role)
    return ApiResponse(data={
        "token": token,
        "user": {"id": user.id, "username": user.username, "name": user.name, "role": user.role},
    })


@router.get("/me", response_model=ApiResponse)
async def me(user: User = Depends(get_current_user)):
    return ApiResponse(data={
        "id": user.id, "username": user.username, "name": user.name, "role": user.role,
    })
