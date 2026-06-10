import os
import logging
from typing import List, Optional

from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

from app.config import settings

logger = logging.getLogger(__name__)


class RAGStore:
    """统一管理两个 Chroma 向量库：
    - resume_samples：数据开发 / 数仓方向校招优质简历样本
    - interview_questions：结构化岗位面试题库（SQL / Hive / Spark / Flink / 场景题 / 行为题）
    """

    _embeddings = None
    _resume_store: Optional[Chroma] = None
    _interview_store: Optional[Chroma] = None

    @classmethod
    def _get_embeddings(cls):
        if cls._embeddings is None:
            logger.info(f"加载向量化模型: {settings.EMBEDDING_MODEL}")
            cls._embeddings = HuggingFaceBgeEmbeddings(
                model_name=settings.EMBEDDING_MODEL,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True, "batch_size": 4},
            )
        return cls._embeddings

    @classmethod
    def _ensure_dir(cls):
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)

    @classmethod
    def get_resume_store(cls) -> Chroma:
        if cls._resume_store is None:
            cls._ensure_dir()
            cls._resume_store = Chroma(
                collection_name=settings.CHROMA_COLLECTION_RESUME,
                embedding_function=cls._get_embeddings(),
                persist_directory=settings.CHROMA_PERSIST_DIR,
            )
        return cls._resume_store

    @classmethod
    def get_interview_store(cls) -> Chroma:
        if cls._interview_store is None:
            cls._ensure_dir()
            cls._interview_store = Chroma(
                collection_name=settings.CHROMA_COLLECTION_INTERVIEW,
                embedding_function=cls._get_embeddings(),
                persist_directory=settings.CHROMA_PERSIST_DIR,
            )
        return cls._interview_store

    # --------- 简历样本库 ---------
    @classmethod
    def upsert_resume_samples(cls, samples: List[dict]) -> int:
        """samples: [{"position":"数据开发实习生","content":"经历文本","tags":["数仓","Spark"]}]"""
        docs: List[Document] = []
        for idx, item in enumerate(samples):
            text = f"【岗位方向】{item.get('position','')}\n\n{item.get('content','')}\n\n【标签】{','.join(item.get('tags',[]))}"
            docs.append(
                Document(
                    page_content=text,
                    metadata={"position": item.get("position", ""), "tags": ",".join(item.get("tags", []))},
                    id=f"resume-{idx}-{abs(hash(text)) % 10**9}",
                )
            )
        store = cls.get_resume_store()
        store.add_documents(docs)
        logger.info(f"已写入简历样本: {len(docs)} 条")
        return len(docs)

    @classmethod
    def query_resume_samples(cls, query: str, position: str = "", k: Optional[int] = None) -> List[str]:
        store = cls.get_resume_store()
        k = k or settings.RAG_TOP_K
        filter_meta = {"position": position} if position else None
        try:
            docs = store.similarity_search(query, k=k, filter=filter_meta)
        except Exception:
            docs = store.similarity_search(query, k=k)
        return [d.page_content for d in docs]

    # --------- 面试题库 ---------
    @classmethod
    def upsert_interview_questions(cls, questions: List[dict]) -> int:
        """questions: [{"category":"SQL","question":"","answer":""}]"""
        docs: List[Document] = []
        for idx, item in enumerate(questions):
            text = f"【分类】{item.get('category','')}\n【问题】{item.get('question','')}\n【参考答案】{item.get('answer','')}"
            docs.append(
                Document(
                    page_content=text,
                    metadata={"category": item.get("category", ""), "position": item.get("position", "")},
                    id=f"q-{idx}-{abs(hash(text)) % 10**9}",
                )
            )
        store = cls.get_interview_store()
        store.add_documents(docs)
        logger.info(f"已写入面试题: {len(docs)} 条")
        return len(docs)

    @classmethod
    def query_interview_questions(cls, query: str, category: str = "", k: Optional[int] = None) -> List[str]:
        store = cls.get_interview_store()
        k = k or settings.RAG_TOP_K
        filter_meta = {"category": category} if category else None
        try:
            docs = store.similarity_search(query, k=k, filter=filter_meta)
        except Exception:
            docs = store.similarity_search(query, k=k)
        return [d.page_content for d in docs]

    # --------- 库存信息 ---------
    @classmethod
    def count(cls) -> dict:
        try:
            r = cls.get_resume_store()._collection.count()
        except Exception:
            r = 0
        try:
            q = cls.get_interview_store()._collection.count()
        except Exception:
            q = 0
        return {"resume_samples": r, "interview_questions": q}
