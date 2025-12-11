"""
会話ペア抽出処理
チャットログから「入力→応答」のペアを生成
"""
from datetime import timedelta
from typing import Optional

from src.models import ChatLog, ConversationPair, Message


class ConversationExtractor:
    """
    会話ペア抽出クラス
    
    対象者の発言の直前の発言を「入力」、対象者の発言を「応答」としてペアを生成
    """

    def __init__(
        self,
        target_user: str,
        max_time_gap_minutes: int = 30,
        include_context: bool = True,
        context_messages: int = 2,
    ):
        """
        Args:
            target_user: 再現対象のユーザー名
            max_time_gap_minutes: 会話として認識する最大の時間差（分）
            include_context: 文脈情報を含めるか
            context_messages: 文脈として含める直前のメッセージ数
        """
        self.target_user = target_user
        self.max_time_gap = timedelta(minutes=max_time_gap_minutes)
        self.include_context = include_context
        self.context_messages = context_messages

    def extract(self, chat_log: ChatLog) -> list[ConversationPair]:
        """チャットログから会話ペアを抽出"""
        if not chat_log.messages:
            return []

        # タイムスタンプでソート
        messages = sorted(chat_log.messages, key=lambda m: m.timestamp)

        pairs = []
        for i, msg in enumerate(messages):
            # 対象者の発言を探す
            if not self._is_target_user(msg.user):
                continue

            # 直前の発言を取得
            prev_msg = self._find_previous_message(messages, i)
            if prev_msg is None:
                continue

            # 時間差チェック
            time_diff = msg.timestamp - prev_msg.timestamp
            if time_diff > self.max_time_gap:
                continue

            # 文脈を構築
            context = ""
            if self.include_context:
                context = self._build_context(messages, i)

            pair = ConversationPair(
                context=context,
                input_message=prev_msg.text,
                output_message=msg.text,
                timestamp=msg.timestamp,
                metadata={
                    "input_user": prev_msg.user,
                    "output_user": msg.user,
                    "time_diff_seconds": time_diff.total_seconds(),
                },
            )
            pairs.append(pair)

        return pairs

    def _is_target_user(self, user: str) -> bool:
        """対象ユーザーかどうか判定"""
        # 大文字小文字を無視して比較
        return user.lower() == self.target_user.lower()

    def _find_previous_message(
        self, messages: list[Message], current_index: int
    ) -> Optional[Message]:
        """直前の他者の発言を探す"""
        for i in range(current_index - 1, -1, -1):
            msg = messages[i]
            # 対象者以外の発言を探す
            if not self._is_target_user(msg.user):
                return msg
        return None

    def _build_context(self, messages: list[Message], current_index: int) -> str:
        """会話の文脈を構築"""
        start_idx = max(0, current_index - self.context_messages - 1)
        context_msgs = messages[start_idx:current_index]

        if not context_msgs:
            return ""

        lines = []
        for msg in context_msgs:
            is_target = self._is_target_user(msg.user)
            speaker = "対象者" if is_target else "他者"
            lines.append(f"{speaker}: {msg.text}")

        return "\n".join(lines)


class MultiUserExtractor:
    """
    複数ユーザーとの会話から抽出
    
    対象者と各ユーザーとの1対1の会話を抽出
    """

    def __init__(
        self,
        target_user: str,
        max_time_gap_minutes: int = 30,
    ):
        self.target_user = target_user
        self.max_time_gap = timedelta(minutes=max_time_gap_minutes)

    def extract(self, chat_log: ChatLog) -> list[ConversationPair]:
        """チャットログから会話ペアを抽出"""
        extractor = ConversationExtractor(
            target_user=self.target_user,
            max_time_gap_minutes=int(self.max_time_gap.total_seconds() / 60),
        )
        return extractor.extract(chat_log)
