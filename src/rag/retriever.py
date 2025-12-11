"""
RAGパイプライン
類似会話を検索してプロンプトに挿入
"""
import os
from pathlib import Path
from typing import Optional

import httpx
import yaml

from .vector_store import VectorStore, create_vector_store


class RAGPipeline:
    """
    RAGパイプラインクラス
    
    1. ユーザー入力を受け取る
    2. 類似会話を検索
    3. プロンプトを構築
    4. LLMに問い合わせ
    5. 回答を返す
    """

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        config_path: Optional[str] = None,
    ):
        """
        Args:
            vector_store: ベクトルストア
            config_path: 設定ファイルパス
        """
        self.vector_store = vector_store or create_vector_store()

        # 設定読み込み
        config_dir = os.getenv("CONFIG_DIR", "/app/config")
        self.config_path = config_path or f"{config_dir}/persona.yaml"
        self.prompt_path = f"{config_dir}/system_prompt.txt"

        self.config = self._load_config()
        self.system_prompt_template = self._load_prompt_template()

    def _load_config(self) -> dict:
        """設定ファイルを読み込み"""
        if os.path.exists(self.config_path):
            with open(self.config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        return {}

    def _load_prompt_template(self) -> str:
        """プロンプトテンプレートを読み込み"""
        if os.path.exists(self.prompt_path):
            with open(self.prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        return "{persona_name}として回答してください。\n\n{conversation_examples}"

    def build_system_prompt(self, similar_conversations: list[dict]) -> str:
        """システムプロンプトを構築"""
        # 設定値を取得
        persona_name = self.config.get("persona_name", "アシスタント")
        persona_description = self.config.get("persona_description", "")
        speaking_style = self.config.get("speaking_style", "")

        # 類似会話を整形
        if similar_conversations:
            conv_examples = []
            for conv in similar_conversations:
                example = f"Q: {conv['input']}\nA: {conv['output']}"
                conv_examples.append(example)
            conversation_examples = "\n\n".join(conv_examples)
        else:
            conversation_examples = "（過去の会話例はありません）"

        # テンプレートに埋め込み
        prompt = self.system_prompt_template.format(
            persona_name=persona_name,
            persona_description=persona_description,
            speaking_style=speaking_style,
            conversation_examples=conversation_examples,
        )

        return prompt

    def get_fallback_prompt(self) -> str:
        """RAGが無効な場合のフォールバックプロンプト"""
        rag_config = self.config.get("rag", {})
        return rag_config.get(
            "fallback_prompt",
            "あなたは親切で知識豊富なAIアシスタントです。ユーザーの質問に対して、分かりやすく丁寧に回答してください。",
        )

    async def query(
        self,
        user_input: str,
        use_rag: bool = True,
    ) -> dict:
        """
        RAGパイプラインを実行

        Returns:
            {
                "response": str,  # LLMの回答
                "similar_conversations": list,  # 使用した類似会話
                "rag_enabled": bool,  # RAGが有効だったか
            }
        """
        similar_conversations = []

        # RAGが有効かつベクトルストアにデータがある場合
        if use_rag and not self.vector_store.is_empty():
            rag_config = self.config.get("rag", {})
            top_k = rag_config.get("top_k", 3)
            threshold = rag_config.get("similarity_threshold", 0.5)

            similar_conversations = self.vector_store.search(
                query=user_input,
                top_k=top_k,
                similarity_threshold=threshold,
            )

        # システムプロンプトを構築
        if similar_conversations:
            system_prompt = self.build_system_prompt(similar_conversations)
            rag_enabled = True
        else:
            system_prompt = self.get_fallback_prompt()
            rag_enabled = False

        # LLMに問い合わせ
        response = await self._call_llm(system_prompt, user_input)

        return {
            "response": response,
            "similar_conversations": similar_conversations,
            "rag_enabled": rag_enabled,
        }

    async def _call_llm(self, system_prompt: str, user_input: str) -> str:
        """Ollama APIを呼び出し"""
        ollama_url = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
        llm_config = self.config.get("llm", {})
        model = llm_config.get("model", "qwen2.5:7b")
        temperature = llm_config.get("temperature", 0.7)

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{ollama_url}/api/chat",
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_input},
                        ],
                        "options": {
                            "temperature": temperature,
                        },
                        "stream": False,
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data.get("message", {}).get("content", "回答を生成できませんでした。")

        except httpx.HTTPError as e:
            return f"LLMへの接続エラー: {str(e)}"
        except Exception as e:
            return f"エラーが発生しました: {str(e)}"

    def reload_config(self):
        """設定を再読み込み"""
        self.config = self._load_config()
        self.system_prompt_template = self._load_prompt_template()


def create_rag_pipeline(
    vector_store: Optional[VectorStore] = None,
) -> RAGPipeline:
    """RAGパイプラインを作成"""
    return RAGPipeline(vector_store=vector_store)
