"""
汎用パーサー
複数のJSONフォーマットに対応する柔軟なパーサー
"""
from datetime import datetime
from typing import Union

from src.models import ChatLog, Message
from .base_parser import BaseParser


class GenericParser(BaseParser):
    """
    汎用JSONパーサー
    
    対応フォーマット:
    1. メッセージ配列形式
       {"messages": [{"timestamp": "...", "user": "...", "text": "..."}, ...]}
    
    2. 単純配列形式
       [{"timestamp": "...", "user": "...", "text": "..."}, ...]
    
    3. Slack風形式
       {"messages": [{"ts": "...", "user": "...", "text": "..."}, ...]}
    """

    def __init__(
        self,
        timestamp_field: str = "timestamp",
        user_field: str = "user",
        text_field: str = "text",
        messages_field: str = "messages",
    ):
        """
        Args:
            timestamp_field: タイムスタンプのフィールド名
            user_field: ユーザー名のフィールド名
            text_field: メッセージ本文のフィールド名
            messages_field: メッセージ配列のフィールド名
        """
        self.timestamp_field = timestamp_field
        self.user_field = user_field
        self.text_field = text_field
        self.messages_field = messages_field

    @property
    def source_name(self) -> str:
        return "generic"

    def parse(self, data: Union[str, dict, list]) -> ChatLog:
        """データをパースしてChatLogを返す"""
        import json

        # 文字列の場合はJSONとしてパース
        if isinstance(data, str):
            data = json.loads(data)

        # メッセージ配列を取得
        if isinstance(data, list):
            raw_messages = data
        elif isinstance(data, dict):
            raw_messages = data.get(self.messages_field, [])
        else:
            raise ValueError(f"サポートされていないデータ形式: {type(data)}")

        messages = []
        for raw in raw_messages:
            msg = self._parse_message(raw)
            if msg:
                messages.append(msg)

        return ChatLog(source=self.source_name, messages=messages)

    def _parse_message(self, raw: dict) -> Message | None:
        """単一メッセージをパース"""
        # テキストの取得（必須）
        text = self._get_field(raw, self.text_field, ["text", "content", "message"])
        if not text:
            return None

        # ユーザーの取得
        user = self._get_field(raw, self.user_field, ["user", "username", "name", "sender"])
        if not user:
            user = "unknown"

        # タイムスタンプの取得とパース
        timestamp_raw = self._get_field(
            raw, self.timestamp_field, ["timestamp", "ts", "time", "datetime", "date"]
        )
        timestamp = self._parse_timestamp(timestamp_raw)

        # スレッドIDの取得（オプション）
        thread_id = raw.get("thread_ts") or raw.get("thread_id")

        return Message(
            timestamp=timestamp,
            user=user,
            text=text,
            thread_id=thread_id,
            metadata={"raw": raw},
        )

    def _get_field(self, data: dict, primary_key: str, fallback_keys: list[str]) -> str | None:
        """フィールドを取得（フォールバック対応）"""
        if primary_key in data:
            return data[primary_key]
        for key in fallback_keys:
            if key in data:
                return data[key]
        return None

    def _parse_timestamp(self, value) -> datetime:
        """様々な形式のタイムスタンプをパース"""
        if value is None:
            return datetime.now()

        # 既にdatetime型の場合
        if isinstance(value, datetime):
            return value

        # 数値の場合（Unixタイムスタンプ）
        if isinstance(value, (int, float)):
            try:
                return datetime.fromtimestamp(value)
            except (ValueError, OSError):
                # 値が大きすぎる場合はミリ秒として扱う
                return datetime.fromtimestamp(value / 1000)

        # 文字列の場合
        if isinstance(value, str):
            # Unixタイムスタンプ形式の文字列
            try:
                ts = float(value)
                return datetime.fromtimestamp(ts)
            except ValueError:
                pass

            # ISO形式
            formats = [
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S.%f%z",
                "%Y-%m-%d %H:%M:%S",
                "%Y/%m/%d %H:%M:%S",
                "%Y-%m-%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue

        # パースできない場合は現在時刻
        return datetime.now()


class SlackParser(GenericParser):
    """Slack形式専用パーサー"""

    def __init__(self):
        super().__init__(
            timestamp_field="ts",
            user_field="user",
            text_field="text",
            messages_field="messages",
        )

    @property
    def source_name(self) -> str:
        return "slack"

    def _parse_message(self, raw: dict) -> Message | None:
        """Slack特有の処理を追加"""
        # subtypeがある場合はシステムメッセージの可能性
        subtype = raw.get("subtype")
        if subtype in ["channel_join", "channel_leave", "channel_topic", "channel_purpose"]:
            return None

        return super()._parse_message(raw)


class DiscordParser(GenericParser):
    """Discord形式専用パーサー"""

    def __init__(self):
        super().__init__(
            timestamp_field="timestamp",
            user_field="author",
            text_field="content",
            messages_field="messages",
        )

    @property
    def source_name(self) -> str:
        return "discord"

    def _parse_message(self, raw: dict) -> Message | None:
        """Discord特有の処理を追加"""
        # authorがオブジェクトの場合
        author = raw.get("author")
        if isinstance(author, dict):
            raw = raw.copy()
            raw["author"] = author.get("username") or author.get("name", "unknown")

        return super()._parse_message(raw)
