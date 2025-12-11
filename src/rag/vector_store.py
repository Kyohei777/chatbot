"""
ベクトルストア
ChromaDBを使用した類似検索
"""
import os
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings

from src.models import ConversationPair
from .embeddings import EmbeddingService, create_embedding_service


class VectorStore:
    """
    ベクトルストアクラス
    
    会話ペアをベクトル化して保存・検索
    """

    COLLECTION_NAME = "conversations"

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        embedding_service: Optional[EmbeddingService] = None,
    ):
        """
        Args:
            persist_dir: ChromaDB永続化ディレクトリ
            embedding_service: Embeddingサービス
        """
        self.persist_dir = persist_dir or os.getenv(
            "CHROMA_PERSIST_DIR", "/app/data/vector_db"
        )
        self.embedding_service = embedding_service or create_embedding_service()
        self._client = None
        self._collection = None

    @property
    def client(self) -> chromadb.ClientAPI:
        """ChromaDBクライアントを遅延初期化"""
        if self._client is None:
            # ディレクトリ作成
            Path(self.persist_dir).mkdir(parents=True, exist_ok=True)

            self._client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=Settings(anonymized_telemetry=False),
            )
        return self._client

    @property
    def collection(self) -> chromadb.Collection:
        """コレクションを取得または作成"""
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                metadata={"description": "人格再現用会話ペアコレクション"},
            )
        return self._collection

    def add_conversations(self, pairs: list[ConversationPair]) -> int:
        """会話ペアを追加"""
        if not pairs:
            return 0

        # テキストとメタデータを準備
        documents = []
        metadatas = []
        ids = []

        for i, pair in enumerate(pairs):
            # Embedding用テキスト
            doc_text = pair.to_embedding_text()
            documents.append(doc_text)

            # メタデータ
            meta = {
                "input": pair.input_message,
                "output": pair.output_message,
                "context": pair.context,
            }
            if pair.timestamp:
                meta["timestamp"] = pair.timestamp.isoformat()
            metadatas.append(meta)

            # ID（タイムスタンプ + インデックス）
            ts = pair.timestamp.isoformat() if pair.timestamp else "unknown"
            ids.append(f"conv_{ts}_{i}")

        # Embeddingを生成
        embeddings = self.embedding_service.embed_texts(documents)

        # ChromaDBに追加
        self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )

        return len(pairs)

    def search(
        self,
        query: str,
        top_k: int = 3,
        similarity_threshold: float = 0.0,
    ) -> list[dict]:
        """類似会話を検索"""
        # クエリをベクトル化
        query_embedding = self.embedding_service.embed_text(query)

        # 検索実行
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        # 結果を整形
        search_results = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 1.0

                # distanceを類似度に変換（ChromaDBはL2距離を使用）
                # 小さいほど類似している
                similarity = 1.0 / (1.0 + distance)

                if similarity >= similarity_threshold:
                    search_results.append(
                        {
                            "input": metadata.get("input", ""),
                            "output": metadata.get("output", ""),
                            "context": metadata.get("context", ""),
                            "similarity": similarity,
                            "document": doc,
                        }
                    )

        return search_results

    def clear(self):
        """コレクションをクリア"""
        self.client.delete_collection(self.COLLECTION_NAME)
        self._collection = None

    def count(self) -> int:
        """保存されている会話数を取得"""
        return self.collection.count()

    def is_empty(self) -> bool:
        """ベクトルストアが空かどうか"""
        return self.count() == 0


def create_vector_store(
    persist_dir: Optional[str] = None,
) -> VectorStore:
    """ベクトルストアを作成"""
    return VectorStore(persist_dir=persist_dir)
