"""知识库服务：文档上传/解析/切块/入库/检索。Embedding 失败自动走关键词检索。"""
import os
import re
from collections import Counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import KnowledgeChunk, KnowledgeDocument
from app.services import embedding_service, vector_store
from app.utils import logger

log = logger.get_logger(__name__)

UPLOAD_DIR = "data/uploads"


def parse_text(file_path: str) -> str:
    """解析文档为纯文本。优先 unstructured，否则按扩展名处理。"""
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext in (".md", ".txt"):
            with open(file_path, encoding="utf-8") as f:
                return f.read()
        from unstructured.partition.auto import partition
        elements = partition(filename=file_path)
        return "\n".join(str(el) for el in elements)
    except Exception as e:
        log.warning(f"unstructured 解析失败，退回 utf-8 直读: {e}")
        try:
            with open(file_path, encoding="utf-8") as f:
                return f.read()
        except Exception:
            return ""


def split_chunks(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """切块：按段落/句子递归切分，遇 Markdown 标题强制切新块。"""
    # 先按 Markdown 标题切段
    parts = re.split(r"(?m)(?=^#{1,6}\s)", text)
    chunks: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(part) <= chunk_size:
            chunks.append(part)
            continue
        # 按段落切
        paras = re.split(r"\n\s*\n", part)
        buf = ""
        for para in paras:
            para = para.strip()
            if not para:
                continue
            if len(buf) + len(para) + 1 > chunk_size and buf:
                chunks.append(buf)
                buf = para
            else:
                buf = (buf + "\n" + para) if buf else para
        if buf:
            chunks.append(buf)
    return chunks


async def process_document(db: AsyncSession, doc_id: int) -> None:
    """后台任务：解析 → 切块 → 入库（DB + 尝试 Chroma）→ 更新状态。"""
    doc = await db.get(KnowledgeDocument, doc_id)
    if doc is None:
        return
    doc.status = "processing"
    await db.commit()

    try:
        text = parse_text(doc.file_path)
        chunks = split_chunks(text)
        chunk_records: list[KnowledgeChunk] = []
        chroma_items: list[dict] = []
        for idx, content in enumerate(chunks):
            rec = KnowledgeChunk(
                document_id=doc.id, content=content, chunk_index=idx, char_count=len(content)
            )
            chunk_records.append(rec)
            chroma_items.append({
                "id": f"doc{doc.id}-{idx}",
                "content": content,
                "metadata": {"document_id": doc.id, "chunk_index": idx},
            })
        db.add_all(chunk_records)
        await db.commit()

        # 尝试向量化入 Chroma（Embedding 不可用则跳过，不影响主流程）
        # chunks 是字符串列表，直接传入
        embeddings = await embedding_service.get_embeddings_batch(chunks)
        if embeddings:
            for item, emb in zip(chroma_items, embeddings):
                item["embedding"] = emb
            vector_store.add_chunks(chroma_items)

        doc.status = "done"
        doc.chunk_count = len(chunks)
        doc.error_msg = ""
    except Exception as e:
        doc.status = "failed"
        doc.error_msg = str(e)
    await db.commit()


async def search(
    db: AsyncSession, query: str, top_k: int = 5, require_active: bool = True
) -> list[dict]:
    """检索：优先向量，失败走关键词。返回 [{content, similarity, metadata}]。"""
    # 尝试向量检索
    emb = await embedding_service.get_embedding(query)
    if emb:
        vec_results = vector_store.search(emb, top_k)
        if vec_results:
            # 向量检索：相似度=1-cosine 距离，真实可比较
            for r in vec_results:
                r["source"] = "vector"
            return vec_results

    # 关键词兜底（Embedding 不可用 / 向量库无结果时）
    terms = embedding_service.tokenize(query)
    rows = await db.scalars(select(KnowledgeChunk).where(
        KnowledgeChunk.is_active.is_(True) if require_active else KnowledgeChunk.is_active.is_not(None)
    ))
    scored: list[tuple[float, KnowledgeChunk]] = []
    for chunk in rows:
        cnt = Counter(embedding_service.tokenize(chunk.content))
        score = sum(cnt[t] for t in terms if t in cnt)
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda x: -x[0])
    return [
        {"id": f"doc{c.document_id}-{c.chunk_index}", "content": c.content,
         "metadata": {"document_id": c.document_id, "chunk_index": c.chunk_index},
         "similarity": None,  # 关键词命中无真实向量相似度，前端显示"关键词匹配"
         "source": "keyword"}
        for s, c in scored[:top_k]
    ]


async def get_chunks(db: AsyncSession, document_id: int) -> list[KnowledgeChunk]:
    rows = await db.scalars(select(KnowledgeChunk).where(
        KnowledgeChunk.document_id == document_id
    ).order_by(KnowledgeChunk.chunk_index))
    return list(rows)


async def disable_chunk(db: AsyncSession, chunk_id: int, active: bool) -> None:
    chunk = await db.get(KnowledgeChunk, chunk_id)
    if chunk:
        chunk.is_active = active
        await db.commit()


async def delete_document(db: AsyncSession, document_id: int) -> None:
    doc = await db.get(KnowledgeDocument, document_id)
    if doc is None:
        return
    from sqlalchemy import delete
    await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id))
    vector_store.delete_by_document(document_id)
    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    await db.delete(doc)
    await db.commit()
