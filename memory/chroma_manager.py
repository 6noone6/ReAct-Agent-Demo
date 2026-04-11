import chromadb
import logging
from typing import Dict, Any

logger = logging.getLogger("Chroma Manager")


class ChromaManager:
    """ChromaDB 访问层。

    仅负责 collection 管理、写入和查询，不承载业务策略。
    """

    def __init__(self, db_path):
        self.client = chromadb.PersistentClient(path=db_path)
        self.collections: Dict[str, Any] = {}

    def get_or_create_coll(self, collection_name: str):
        """按需获取或创建 collection，并在进程内缓存句柄。"""
        if collection_name not in self.collections:
            collection = self.client.get_or_create_collection(name=collection_name)
            self.collections[collection_name] = collection
            logger.info(f"📂 Collection 已加载: {collection_name}")
        return self.collections[collection_name]

    def add_memory(self, collection_name: str, input_: str, id_: str, metadata: dict | None = None, ):
        """写入一条记忆文档。

        参数约定：
        - input_: 文本内容
        - id_: 全局唯一 ID（推荐 UUID）
        - metadata: 可选附加标签
        """
        collection = self.get_or_create_coll(collection_name)
        collection.add(
            documents=[input_],
            metadatas=[metadata] if metadata else None,
            ids=[id_]
        )
        logger.info(f"📥 写入 {collection_name} 成功")

    def query_memory(self, collection_name: str, query: str, n_results: int):
        """按语义相关性查询记忆，返回文档列表。"""
        collection = self.get_or_create_coll(collection_name)

        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )

        memories = results.get('documents', [[]])[0]
        return memories
