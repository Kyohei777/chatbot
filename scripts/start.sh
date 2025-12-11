#!/bin/bash
# サービス起動スクリプト

set -e

echo "サービスを起動中..."
docker-compose up -d

echo
echo "起動状態を確認中..."
sleep 5

docker-compose ps

echo
echo "========================================"
echo " サービス起動完了"
echo "========================================"
echo
echo "アクセス先:"
echo "  - チャットUI: http://localhost:3000"
echo "  - RAG API: http://localhost:8000"
echo "  - Ollama API: http://localhost:11434"
echo
