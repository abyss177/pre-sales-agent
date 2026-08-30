"""用户管理接口（admin）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_roles
from app.models.db_models import User
from app.models.schemas import ApiResponse, UserCreate, UserUpdate
from app.utils.auth import hash_password

router = APIRouter(prefix="/api/v1/admin/users", tags=["users"])


@router.get("", response_model=ApiResponse)
async def list_users(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("admin"))):
    rows = await db.scalars(select(User).order_by(User.id))
    return ApiResponse(data={"users": [
        {"id": u.id, "username": u.username, "name": u.name, "role": u.role,
         "is_active": u.is_active, "created_at": u.created_at}
        for u in rows
    ]})


@router.post("", response_model=ApiResponse)
async def create_user(req: UserCreate, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("admin"))):
    exists = await db.scalar(select(User).where(User.username == req.username))
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(username=req.username, password_hash=hash_password(req.password),
                name=req.name, role=req.role)
    db.add(user)
    await db.commit()
    return ApiResponse(data={"id": user.id})


@router.put("/{user_id}", response_model=ApiResponse)
async def update_user(user_id: int, req: UserUpdate, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("admin"))):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if req.name is not None:
        user.name = req.name
    if req.role is not None:
        user.role = req.role
    if req.is_active is not None:
        user.is_active = req.is_active
    await db.commit()
    return ApiResponse(data={"updated": True})
