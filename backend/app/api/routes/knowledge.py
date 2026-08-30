"""知识库管理接口。"""
import os
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_roles
from app.core import knowledge_base
from app.models.db_models import KnowledgeChunk, KnowledgeDocument, User
from app.models.schemas import ApiResponse, SearchRequest
from app.tasks.document_processor import process_document_task

router = APIRouter(prefix="/api/v1/admin/knowledge", tags=["knowledge"])

UPLOAD_DIR = "data/uploads"


@router.post("/upload", response_model=ApiResponse)
async def upload_document(
    file: UploadFile,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ops", "admin", "manager")),
):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1] or ".md"
    path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(path, "wb") as f:
        f.write(await file.read())

    doc = KnowledgeDocument(
        name=file.filename or "unnamed", file_path=path, file_type=ext.lstrip("."), status="pending"
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    background.add_task(process_document_task, doc.id)
    return ApiResponse(data={"document_id": doc.id, "status": "pending"})


@router.get("/documents", response_model=ApiResponse)
async def list_documents(db: AsyncSession = Depends(get_db),
                         _: User = Depends(require_roles("ops", "admin", "manager"))):
    rows = await db.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc()))
    return ApiResponse(data={"documents": [
        {"id": d.id, "name": d.name, "file_type": d.file_type, "status": d.status,
         "chunk_count": d.chunk_count, "created_at": d.created_at, "error_msg": d.error_msg}
        for d in rows
    ]})


@router.delete("/documents/{doc_id}", response_model=ApiResponse)
async def delete_document(doc_id: int, db: AsyncSession = Depends(get_db),
                          _: User = Depends(require_roles("ops", "admin", "manager"))):
    await knowledge_base.delete_document(db, doc_id)
    return ApiResponse(data={"deleted": True})


@router.post("/search-test", response_model=ApiResponse)
async def search_test(req: SearchRequest, db: AsyncSession = Depends(get_db),
                      _: User = Depends(require_roles("ops", "admin", "manager"))):
    results = await knowledge_base.search(db, req.query, top_k=req.top_k)
    return ApiResponse(data={"results": results})


@router.get("/chunks/{doc_id}", response_model=ApiResponse)
async def get_chunks(doc_id: int, db: AsyncSession = Depends(get_db),
                     _: User = Depends(require_roles("ops", "admin", "manager"))):
    chunks = await knowledge_base.get_chunks(db, doc_id)
    return ApiResponse(data={"chunks": [
        {"id": c.id, "content": c.content, "chunk_index": c.chunk_index,
         "char_count": c.char_count, "is_active": c.is_active}
        for c in chunks
    ]})


@router.put("/chunks/{chunk_id}/toggle", response_model=ApiResponse)
async def toggle_chunk(chunk_id: int, body: dict, db: AsyncSession = Depends(get_db),
                       _: User = Depends(require_roles("ops", "admin", "manager"))):
    await knowledge_base.disable_chunk(db, chunk_id, bool(body.get("active", False)))
    return ApiResponse(data={"updated": True})
