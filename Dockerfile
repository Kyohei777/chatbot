FROM python:3.11-slim

WORKDIR /app

# システム依存パッケージのインストール
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Pythonパッケージのインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードのコピー
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY config/ ./config/

# データディレクトリの作成
RUN mkdir -p /app/data/chat_logs /app/data/vector_db

# 環境変数のデフォルト値
ENV PYTHONPATH=/app
ENV OLLAMA_BASE_URL=http://ollama:11434
ENV CHROMA_PERSIST_DIR=/app/data/vector_db
ENV CHAT_LOGS_DIR=/app/data/chat_logs
ENV CONFIG_DIR=/app/config

# FastAPIサーバーの起動
EXPOSE 8000
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
