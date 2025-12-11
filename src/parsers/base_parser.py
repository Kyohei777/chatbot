"""
ベースパーサー
各データソース用パーサーの基底クラス
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Union

from src.models import ChatLog


class BaseParser(ABC):
    """パーサーの基底クラス"""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """データソース名を返す"""
        pass

    @abstractmethod
    def parse(self, data: Union[str, dict, list]) -> ChatLog:
        """データをパースしてChatLogを返す"""
        pass

    def parse_file(self, file_path: Union[str, Path]) -> ChatLog:
        """ファイルからデータを読み込んでパース"""
        import json

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"ファイルが見つかりません: {file_path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return self.parse(data)

    def parse_directory(self, dir_path: Union[str, Path]) -> ChatLog:
        """ディレクトリ内の全JSONファイルをパース"""
        import json

        path = Path(dir_path)
        if not path.exists():
            raise FileNotFoundError(f"ディレクトリが見つかりません: {dir_path}")

        all_messages = []
        for json_file in sorted(path.glob("*.json")):
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            chat_log = self.parse(data)
            all_messages.extend(chat_log.messages)

        return ChatLog(source=self.source_name, messages=all_messages)
