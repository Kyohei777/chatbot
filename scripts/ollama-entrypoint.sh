#!/bin/bash
# Ollamaのエントリーポイントスクリプト
# サーバー起動後に指定したモデルを自動でダウンロード

# Ollamaサーバーをバックグラウンドで起動
ollama serve &
SERVER_PID=$!

# サーバーの起動を待機
echo "Ollamaサーバーの起動を待機中..."
sleep 5

# サーバーが起動するまでリトライ
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "Ollamaサーバーが起動しました"
        break
    fi
    echo "サーバー起動待機中... ($i/30)"
    sleep 2
done

# モデルをダウンロード（まだダウンロードされていない場合）
echo "qwen2.5:7b モデルを確認中..."
if ! ollama list | grep -q "qwen2.5:7b"; then
    echo "qwen2.5:7b モデルをダウンロード中..."
    ollama pull qwen2.5:7b
    echo "ダウンロード完了"
else
    echo "qwen2.5:7b モデルは既にダウンロード済みです"
fi

# フォアグラウンドプロセスとしてサーバーを維持
wait $SERVER_PID
