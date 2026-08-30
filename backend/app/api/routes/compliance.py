"""质检管理接口：拦截记录 / 违禁词 / 审核。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_roles
from app.models.db_models import BlockWord, ComplianceRecord, User
from app.models.schemas import ApiResponse

router = APIRouter(prefix="/api/v1/admin/compliance", tags=["compliance"])


@router.get("/records", response_model=ApiResponse)
async def list_records(verdict: str = "", db: AsyncSession = Depends(get_db),
                       _: User = Depends(require_roles("qa", "admin"))):
    stmt = select(ComplianceRecord).order_by(ComplianceRecord.id.desc()).limit(200)
    rows = await db.scalars(stmt)
    out = []
    for r in rows:
        if verdict and r.verdict != verdict:
            continue
        out.append({
            "id": r.id, "session_id": r.session_id, "verdict": r.verdict,
            "check_detail": r.check_detail, "matched_word": r.matched_word,
            "action": r.action, "review_status": r.review_status, "created_at": r.created_at,
        })
    return ApiResponse(data={"records": out})


@router.put("/records/{record_id}/review", response_model=ApiResponse)
async def review_record(record_id: int, body: dict, db: AsyncSession = Depends(get_db),
                        _: User = Depends(require_roles("qa", "admin"))):
    rec = await db.get(ComplianceRecord, record_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    rec.review_status = body.get("status", "pending")  # violation / false_positive
    await db.commit()
    return ApiResponse(data={"reviewed": True})


@router.get("/block-words", response_model=ApiResponse)
async def list_words(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("qa", "admin"))):
    rows = await db.scalars(select(BlockWord).order_by(BlockWord.category))
    return ApiResponse(data={"words": [
        {"id": w.id, "word": w.word, "category": w.category, "severity": w.severity, "is_active": w.is_active}
        for w in rows
    ]})


@router.post("/block-words", response_model=ApiResponse)
async def create_word(p: dict, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("qa", "admin"))):
    w = BlockWord(word=p["word"], category=p.get("category", "absolute"), severity=p.get("severity", "high"))
    db.add(w)
    await db.commit()
    return ApiResponse(data={"id": w.id})


@router.put("/block-words/{word_id}", response_model=ApiResponse)
async def update_word(word_id: int, p: dict, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("qa", "admin"))):
    w = await db.get(BlockWord, word_id)
    if w is None:
        raise HTTPException(status_code=404, detail="违禁词不存在")
    if "word" in p:
        w.word = p["word"]
    if "category" in p:
        w.category = p["category"]
    if "is_active" in p:
        w.is_active = p["is_active"]
    await db.commit()
    return ApiResponse(data={"updated": True})


@router.delete("/block-words/{word_id}", response_model=ApiResponse)
async def delete_word(word_id: int, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("qa", "admin"))):
    w = await db.get(BlockWord, word_id)
    if w:
        await db.delete(w)
        await db.commit()
    return ApiResponse(data={"deleted": True})
