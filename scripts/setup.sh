#!/bin/bash
# 初期セットアップスクリプト

set -e

echo "========================================"
echo " 人格再現AIチャットボット セットアップ"
echo "========================================"
echo

# ディレクトリ作成
echo "ディレクトリを作成中..."
mkdir -p data/chat_logs
mkdir -p data/vector_db
mkdir -p config

echo "完了"
echo

# Docker Compose起動
echo "Dockerコンテナを起動中..."
docker-compose up -d

echo
echo "コンテナの起動を待機中..."
sleep 10

# Ollamaモデルのダウンロード
echo
echo "LLMモデルをダウンロード中（初回のみ数分かかります）..."
docker exec ollama ollama pull qwen2.5:7b

echo
echo "========================================"
echo " セットアップ完了!"
echo "========================================"
echo
echo "次のステップ:"
echo "1. ブラウザで http://localhost:3000 を開く"
echo "2. チャット履歴JSONを data/chat_logs/ に配置"
echo "3. 以下のコマンドでベクトルDBを構築:"
echo "   docker exec rag-service python scripts/build_vectordb.py --target-user '対象者名'"
echo
