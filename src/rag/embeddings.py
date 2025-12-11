"""
Embedding処理
テキストをベクトルに変換
"""
import os
from typing import Optional

from langchain_community.embeddings import HuggingFaceEmbeddings


class EmbeddingService:
    """
    Embeddingサービス
    
    テキストをベクトルに変換する機能を提供
    """

    def __init__(
        self,
        model_name: str = "intfloat/multilingual-e5-large",
        cache_dir: Optional[str] = None,
        device: str = "cpu",
    ):
        """
        Args:
            model_name: 使用するEmbeddingモデル名
            cache_dir: モデルキャッシュディレクトリ
            device: 使用デバイス（"cpu" or "cuda"）
        """
        self.model_name = model_name
        self.cache_dir = cache_dir or os.getenv(
            "EMBEDDING_CACHE_DIR", "/app/data/embedding_cache"
        )
        self.device = device
        self._embeddings = None

    @property
    def embeddings(self) -> HuggingFaceEmbeddings:
        """Embeddingsインスタンスを遅延初期化"""
        if self._embeddings is None:
            self._embeddings = HuggingFaceEmbeddings(
                model_name=self.model_name,
                cache_folder=self.cache_dir,
                model_kwargs={"device": self.device},
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embeddings

    def embed_text(self, text: str) -> list[float]:
        """単一テキストをベクトルに変換"""
        return self.embeddings.embed_query(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """複数テキストをベクトルに変換"""
        return self.embeddings.embed_documents(texts)


def create_embedding_service(
    model_name: Optional[str] = None,
    cache_dir: Optional[str] = None,
) -> EmbeddingService:
    """設定からEmbeddingServiceを作成"""
    import yaml

    config_path = os.getenv("CONFIG_DIR", "/app/config") + "/persona.yaml"

    # デフォルト値
    default_model = "intfloat/multilingual-e5-large"
    default_cache = "/app/data/embedding_cache"

    # 設定ファイルから読み込み
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            embedding_config = config.get("embedding", {})
            if model_name is None:
                model_name = embedding_config.get("model", default_model)
            if cache_dir is None:
                cache_dir = embedding_config.get("cache_dir", default_cache)

    return EmbeddingService(
        model_name=model_name or default_model,
        cache_dir=cache_dir or default_cache,
    )
