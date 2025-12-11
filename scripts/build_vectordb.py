"""
ベクトルDB構築スクリプト
チャット履歴JSONからベクトルDBを構築
"""
import argparse
import os
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.parsers import GenericParser, SlackParser, DiscordParser
from src.processors import ConversationExtractor, create_default_cleaner
from src.rag import create_vector_store


def main():
    parser = argparse.ArgumentParser(
        description="チャット履歴からベクトルDBを構築"
    )
    parser.add_argument(
        "--target-user",
        required=True,
        help="再現対象のユーザー名",
    )
    parser.add_argument(
        "--input-dir",
        default=None,
        help="チャットログディレクトリ（デフォルト: data/chat_logs/）",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="ベクトルDB出力ディレクトリ（デフォルト: data/vector_db/）",
    )
    parser.add_argument(
        "--parser",
        choices=["generic", "slack", "discord"],
        default="generic",
        help="使用するパーサー",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="既存のベクトルDBをクリアしてから構築",
    )

    args = parser.parse_args()

    # ディレクトリ設定
    if args.input_dir:
        input_dir = Path(args.input_dir)
    else:
        input_dir = Path(os.getenv("CHAT_LOGS_DIR", "data/chat_logs"))

    if args.output_dir:
        output_dir = args.output_dir
    else:
        output_dir = os.getenv("CHROMA_PERSIST_DIR", "data/vector_db")

    print(f"入力ディレクトリ: {input_dir}")
    print(f"出力ディレクトリ: {output_dir}")
    print(f"対象ユーザー: {args.target_user}")
    print(f"パーサー: {args.parser}")
    print()

    # ディレクトリ確認
    if not input_dir.exists():
        print(f"エラー: 入力ディレクトリが見つかりません: {input_dir}")
        sys.exit(1)

    json_files = list(input_dir.glob("*.json"))
    if not json_files:
        print(f"エラー: JSONファイルが見つかりません: {input_dir}")
        sys.exit(1)

    print(f"見つかったJSONファイル: {len(json_files)}件")

    # パーサー選択
    if args.parser == "slack":
        chat_parser = SlackParser()
    elif args.parser == "discord":
        chat_parser = DiscordParser()
    else:
        chat_parser = GenericParser()

    # プロセッサー初期化
    extractor = ConversationExtractor(target_user=args.target_user)
    cleaner = create_default_cleaner()

    # ベクトルストア初期化
    vector_store = create_vector_store(persist_dir=output_dir)

    if args.clear:
        print("既存のベクトルDBをクリアしています...")
        vector_store.clear()

    # 処理
    total_messages = 0
    total_pairs = 0

    for json_file in json_files:
        print(f"処理中: {json_file.name}")

        try:
            # パース
            chat_log = chat_parser.parse_file(json_file)
            msg_count = len(chat_log.messages)
            total_messages += msg_count
            print(f"  メッセージ数: {msg_count}")

            # クリーニング
            chat_log = cleaner.clean_chat_log(chat_log)
            print(f"  クリーニング後: {len(chat_log.messages)}")

            # 会話ペア抽出
            pairs = extractor.extract(chat_log)
            print(f"  抽出ペア数: {len(pairs)}")

            # ペアのクリーニング
            pairs = cleaner.clean_conversation_pairs(pairs)
            print(f"  クリーニング後ペア数: {len(pairs)}")

            # ベクトルストアに追加
            if pairs:
                added = vector_store.add_conversations(pairs)
                total_pairs += added
                print(f"  追加完了: {added}件")

        except Exception as e:
            print(f"  エラー: {str(e)}")

        print()

    print("=" * 50)
    print(f"完了!")
    print(f"処理メッセージ数: {total_messages}")
    print(f"追加ペア数: {total_pairs}")
    print(f"ベクトルDB合計: {vector_store.count()}件")


if __name__ == "__main__":
    main()
