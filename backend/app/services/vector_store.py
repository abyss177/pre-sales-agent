"""向量库：Chroma 封装。Embedding 不可用时自动降级为纯文本检索（由 knowledge_base 处理）。"""
from app.config.settings import get_settings
from app.utils import logger

settings = get_settings()
log = logger.get_logger(__name__)

_client = None
_collection = None


def get_collection():
    """懒加载 Chroma collection。Chroma 不可用返回 None。"""
    global _client, _collection
    if _collection is not None:
        return _collection
    try:
        import chromadb
        _client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        _collection = _client.get_or_create_collection(
            name="product_docs",
            metadata={"hnsw:space": "cosine"},
        )
    except Exception as e:
        log.warning(f"Chroma 初始化失败（知识库将使用关键词检索）: {e}")
        _collection = None
    return _collection


def add_chunks(chunks: list[dict]) -> bool:
    """chunks: [{id, content, embedding, metadata}]。返回是否成功。"""
    col = get_collection()
    if col is None:
        return False
    try:
        col.upsert(
            ids=[c["id"] for c in chunks],
            documents=[c["content"] for c in chunks],
            embeddings=[c["embedding"] for c in chunks],
            metadatas=[c["metadata"] for c in chunks],
        )
        return True
    except Exception as e:
        log.warning(f"Chroma upsert 失败: {e}")
        return False


def search(query_embedding: list[float], top_k: int = 5) -> list[dict] | None:
    col = get_collection()
    if col is None:
        return None
    try:
        res = col.query(query_embeddings=[query_embedding], n_results=top_k)
        out = []
        ids = res.get("ids", [[]])[0]
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        for i in range(len(ids)):
            out.append({
                "id": ids[i],
                "content": docs[i],
                "metadata": metas[i],
                "similarity": 1 - dists[i] if i < len(dists) else 0,
            })
        return out
    except Exception as e:
        log.warning(f"Chroma 查询失败: {e}")
        return None


def delete_by_document(document_id: int) -> None:
    col = get_collection()
    if col is None:
        return
    try:
        col.delete(where={"document_id": document_id})
    except Exception as e:
        log.warning(f"Chroma 删除失败: {e}")
