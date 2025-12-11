"""
データクレンジング処理
不要なメッセージの除去、正規化処理
"""
import re
from typing import Callable

from src.models import ChatLog, Message, ConversationPair


class DataCleaner:
    """
    データクレンジングクラス
    
    - システムメッセージの除去
    - URL/メンションの正規化
    - 空白・改行の正規化
    """

    def __init__(
        self,
        remove_urls: bool = True,
        remove_mentions: bool = True,
        remove_system_messages: bool = True,
        min_message_length: int = 1,
        max_message_length: int = 1000,
        custom_filters: list[Callable[[str], bool]] | None = None,
    ):
        """
        Args:
            remove_urls: URLを除去または置換するか
            remove_mentions: メンションを除去または置換するか
            remove_system_messages: システムメッセージを除去するか
            min_message_length: 最小メッセージ長
            max_message_length: 最大メッセージ長
            custom_filters: カスタムフィルタ関数のリスト（Trueで除去）
        """
        self.remove_urls = remove_urls
        self.remove_mentions = remove_mentions
        self.remove_system_messages = remove_system_messages
        self.min_message_length = min_message_length
        self.max_message_length = max_message_length
        self.custom_filters = custom_filters or []

        # システムメッセージのパターン
        self.system_patterns = [
            r"^.+が参加しました",
            r"^.+が退出しました",
            r"^.+がチャンネル.+を作成しました",
            r"^.+がトピックを.+に変更しました",
            r"^.+がファイルを共有しました",
            r"^.+が写真を送信しました",
            r"^.+がスタンプを送信しました",
            r"^<.*>$",  # 空のメンションのみ
        ]

    def clean_chat_log(self, chat_log: ChatLog) -> ChatLog:
        """チャットログをクリーニング"""
        cleaned_messages = []
        for msg in chat_log.messages:
            cleaned_msg = self.clean_message(msg)
            if cleaned_msg:
                cleaned_messages.append(cleaned_msg)

        return ChatLog(source=chat_log.source, messages=cleaned_messages)

    def clean_message(self, message: Message) -> Message | None:
        """単一メッセージをクリーニング"""
        text = message.text

        # システムメッセージチェック
        if self.remove_system_messages and self._is_system_message(text):
            return None

        # テキストの正規化
        text = self._normalize_text(text)

        # 長さチェック
        if len(text) < self.min_message_length:
            return None
        if len(text) > self.max_message_length:
            text = text[: self.max_message_length]

        # カスタムフィルタ
        for filter_func in self.custom_filters:
            if filter_func(text):
                return None

        return Message(
            timestamp=message.timestamp,
            user=message.user,
            text=text,
            thread_id=message.thread_id,
            metadata=message.metadata,
        )

    def clean_conversation_pairs(
        self, pairs: list[ConversationPair]
    ) -> list[ConversationPair]:
        """会話ペアをクリーニング"""
        cleaned_pairs = []
        for pair in pairs:
            cleaned_pair = self.clean_pair(pair)
            if cleaned_pair:
                cleaned_pairs.append(cleaned_pair)
        return cleaned_pairs

    def clean_pair(self, pair: ConversationPair) -> ConversationPair | None:
        """単一の会話ペアをクリーニング"""
        input_text = self._normalize_text(pair.input_message)
        output_text = self._normalize_text(pair.output_message)

        # 入力または出力が空の場合は除去
        if not input_text or not output_text:
            return None

        # 長さチェック
        if len(input_text) < self.min_message_length:
            return None
        if len(output_text) < self.min_message_length:
            return None

        return ConversationPair(
            context=pair.context,
            input_message=input_text,
            output_message=output_text,
            timestamp=pair.timestamp,
            metadata=pair.metadata,
        )

    def _is_system_message(self, text: str) -> bool:
        """システムメッセージかどうか判定"""
        for pattern in self.system_patterns:
            if re.match(pattern, text):
                return True
        return False

    def _normalize_text(self, text: str) -> str:
        """テキストを正規化"""
        # URL処理
        if self.remove_urls:
            text = re.sub(r"https?://\S+", "[URL]", text)

        # メンション処理
        if self.remove_mentions:
            # Slack形式: <@U12345>
            text = re.sub(r"<@\w+>", "[ユーザー]", text)
            # Discord形式: <@123456789>
            text = re.sub(r"<@!?\d+>", "[ユーザー]", text)
            # 一般的な @メンション
            text = re.sub(r"@\w+", "[ユーザー]", text)

        # 連続する空白を1つに
        text = re.sub(r" +", " ", text)

        # 連続する改行を1つに
        text = re.sub(r"\n+", "\n", text)

        # 前後の空白を除去
        text = text.strip()

        return text


def create_default_cleaner() -> DataCleaner:
    """デフォルト設定のクリーナーを作成"""
    return DataCleaner(
        remove_urls=True,
        remove_mentions=True,
        remove_system_messages=True,
        min_message_length=2,
        max_message_length=500,
    )
