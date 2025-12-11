# 人格再現AIチャットボット

対象者のチャット履歴を使用して、その人物の発言スタイルを再現するローカルAIチャットボットです。

## 特徴

- **段階的機能**: チャット履歴がなくても汎用チャットボットとして動作。履歴追加後に人格再現機能が有効化
- **ローカル完結**: すべてローカル環境で動作（プライバシー保護）
- **Docker構成**: コンテナ化により環境構築・運用が簡単

## 必要環境

- Docker & Docker Compose
- NVIDIA GPU（RTX 4060 8GB以上推奨）
- NVIDIA Container Toolkit
- RAM 16GB以上

## クイックスタート

### 1. 初期セットアップ

```bash
# リポジトリをクローンして移動
cd chatbot

# セットアップスクリプトを実行
chmod +x scripts/*.sh
./scripts/setup.sh
```

### 2. チャットを開始

ブラウザで http://localhost:3000 を開いてチャットを開始できます。

この時点では汎用AIとして動作します。

### 3. 人格再現機能を有効化

チャット履歴JSONを追加して、対象者の発言スタイルを学習させます。

```bash
# 1. JSONファイルを配置
cp /path/to/chat_history.json data/chat_logs/

# 2. ベクトルDBを構築
docker exec rag-service python scripts/build_vectordb.py --target-user "対象者の名前"

# 3. サービスを再起動
docker-compose restart rag-service
```

## ディレクトリ構成

```
chatbot/
├── docker-compose.yml    # Docker構成
├── Dockerfile            # RAGサービス用
├── requirements.txt      # Python依存関係
├── config/
│   ├── system_prompt.txt # システムプロンプト
│   └── persona.yaml      # ペルソナ設定
├── data/
│   ├── chat_logs/        # チャット履歴JSON配置場所
│   └── vector_db/        # ベクトルDB（自動生成）
├── src/
│   ├── api/              # FastAPI
│   ├── models/           # データモデル
│   ├── parsers/          # JSONパーサー
│   ├── processors/       # データ処理
│   └── rag/              # RAGパイプライン
└── scripts/
    ├── setup.sh          # 初期セットアップ
    ├── start.sh          # 起動
    ├── stop.sh           # 停止
    └── build_vectordb.py # ベクトルDB構築
```

## チャット履歴JSONの形式

以下の形式のJSONファイルに対応しています：

```json
{
  "messages": [
    {
      "timestamp": "2024-01-15T10:30:00",
      "user": "ユーザー名",
      "text": "メッセージ内容"
    }
  ]
}
```

または単純な配列形式：

```json
[
  {
    "timestamp": "2024-01-15T10:30:00",
    "user": "ユーザー名",
    "text": "メッセージ内容"
  }
]
```

Slack/Discord形式にも対応しています。

## 設定

### config/persona.yaml

ペルソナの設定ファイルです。対象者の特徴を記述します。

```yaml
persona_name: "対象者の名前"
persona_description: |
  人物の説明
speaking_style: |
  - 口調の特徴
  - よく使う言い回し
```

### LLMモデルの変更

`config/persona.yaml` の `llm.model` を変更します：

```yaml
llm:
  model: "qwen2.5:7b"  # または gemma2:9b, llama3.1:8b など
```

変更後、モデルをダウンロード：

```bash
docker exec ollama ollama pull <モデル名>
```

## API エンドポイント

RAGサービス（http://localhost:8000）は以下のAPIを提供します：

| エンドポイント | メソッド | 説明 |
|---------------|---------|------|
| `/` | GET | ステータス確認 |
| `/health` | GET | ヘルスチェック |
| `/chat` | POST | チャット |
| `/build` | POST | ベクトルDB構築 |
| `/reload` | POST | 設定再読み込み |
| `/stats` | GET | 統計情報 |

### チャットAPI例

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "こんにちは", "use_rag": true}'
```

## トラブルシューティング

### GPUが認識されない

NVIDIA Container Toolkitがインストールされているか確認：

```bash
nvidia-smi
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi
```

### モデルのダウンロードが遅い

初回ダウンロードには数分〜十数分かかることがあります。

### メモリ不足エラー

8GBモデルが動作しない場合は、より小さいモデルを試してください：

```bash
docker exec ollama ollama pull qwen2.5:3b
```

## ライセンス

MIT License
