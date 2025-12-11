"""
データモデル定義
チャット履歴や会話ペアのデータ構造を定義
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Message(BaseModel):
    """単一のチャットメッセージ"""
    timestamp: datetime
    user: str
    text: str
    thread_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class ConversationPair(BaseModel):
    """会話ペア（入力→応答）"""
    context: str = ""  # 会話の文脈・状況説明
    input_message: str  # 入力（質問・発言）
    output_message: str  # 対象者の応答
    timestamp: Optional[datetime] = None
    metadata: dict = Field(default_factory=dict)

    def to_embedding_text(self) -> str:
        """Embedding用のテキストを生成"""
        parts = []
        if self.context:
            parts.append(f"状況: {self.context}")
        parts.append(f"入力: {self.input_message}")
        parts.append(f"応答: {self.output_message}")
        return "\n".join(parts)

    def to_display_text(self) -> str:
        """表示用のテキストを生成"""
        return f"Q: {self.input_message}\nA: {self.output_message}"


class ChatLog(BaseModel):
    """チャットログ全体"""
    source: str = "unknown"  # データソース（slack, line, discord, etc.）
    messages: list[Message] = Field(default_factory=list)


class ProcessedData(BaseModel):
    """処理済みデータ"""
    source: str
    target_user: str  # 再現対象のユーザー名
    conversation_pairs: list[ConversationPair] = Field(default_factory=list)
    raw_message_count: int = 0
    pair_count: int = 0
