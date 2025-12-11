"""
FastAPI メインアプリケーション
チャットAPIエンドポイントを提供
"""
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.rag import RAGPipeline, VectorStore, create_rag_pipeline, create_vector_store


# グローバル変数
rag_pipeline: Optional[RAGPipeline] = None
vector_store: Optional[VectorStore] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """アプリケーション起動・終了時の処理"""
    global rag_pipeline, vector_store

    print("RAGサービスを初期化中...")

    # ベクトルストアとRAGパイプラインの初期化
    vector_store = create_vector_store()
    rag_pipeline = create_rag_pipeline(vector_store=vector_store)

    # ベクトルストアの状態を表示
    count = vector_store.count()
    if count > 0:
        print(f"ベクトルストアに {count} 件の会話データがあります。RAGが有効です。")
    else:
        print("ベクトルストアは空です。汎用チャットモードで動作します。")

    yield

    print("RAGサービスを終了します...")


# FastAPIアプリケーション
app = FastAPI(
    title="人格再現AIチャットボット RAGサービス",
    description="チャット履歴を使った人格再現RAGパイプライン",
    version="1.0.0",
    lifespan=lifespan,
)

# CORSミドルウェア（Open WebUIからのアクセス用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# リクエスト/レスポンスモデル
class ChatRequest(BaseModel):
    """チャットリクエスト"""
    message: str
    use_rag: bool = True


class ChatResponse(BaseModel):
    """チャットレスポンス"""
    response: str
    rag_enabled: bool
    similar_conversations_count: int


class StatusResponse(BaseModel):
    """ステータスレスポンス"""
    status: str
    vector_store_count: int
    rag_available: bool


class BuildRequest(BaseModel):
    """ベクトルDB構築リクエスト"""
    target_user: str
    clear_existing: bool = False


class BuildResponse(BaseModel):
    """ベクトルDB構築レスポンス"""
    success: bool
    message: str
    pairs_added: int


# エンドポイント
@app.get("/", response_model=StatusResponse)
async def root():
    """ステータス確認"""
    count = vector_store.count() if vector_store else 0
    return StatusResponse(
        status="running",
        vector_store_count=count,
        rag_available=count > 0,
    )


@app.get("/health")
async def health():
    """ヘルスチェック"""
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """チャットエンドポイント"""
    if not rag_pipeline:
        raise HTTPException(status_code=500, detail="RAGパイプラインが初期化されていません")

    result = await rag_pipeline.query(
        user_input=request.message,
        use_rag=request.use_rag,
    )

    return ChatResponse(
        response=result["response"],
        rag_enabled=result["rag_enabled"],
        similar_conversations_count=len(result["similar_conversations"]),
    )


@app.post("/build", response_model=BuildResponse)
async def build_vector_db(request: BuildRequest):
    """
    ベクトルDBを構築
    
    data/chat_logs/ 内のJSONファイルを読み込んで処理
    """
    if not vector_store:
        raise HTTPException(status_code=500, detail="ベクトルストアが初期化されていません")

    try:
        from pathlib import Path
        from src.parsers import GenericParser
        from src.processors import ConversationExtractor, create_default_cleaner

        # 既存データをクリア
        if request.clear_existing:
            vector_store.clear()

        # チャットログディレクトリ
        chat_logs_dir = Path(os.getenv("CHAT_LOGS_DIR", "/app/data/chat_logs"))

        if not chat_logs_dir.exists():
            return BuildResponse(
                success=False,
                message=f"チャットログディレクトリが見つかりません: {chat_logs_dir}",
                pairs_added=0,
            )

        # JSONファイルを処理
        parser = GenericParser()
        extractor = ConversationExtractor(target_user=request.target_user)
        cleaner = create_default_cleaner()

        total_pairs = 0
        for json_file in chat_logs_dir.glob("*.json"):
            # パース
            chat_log = parser.parse_file(json_file)

            # クリーニング
            chat_log = cleaner.clean_chat_log(chat_log)

            # 会話ペア抽出
            pairs = extractor.extract(chat_log)

            # クリーニング
            pairs = cleaner.clean_conversation_pairs(pairs)

            # ベクトルストアに追加
            if pairs:
                added = vector_store.add_conversations(pairs)
                total_pairs += added

        # 設定を再読み込み
        if rag_pipeline:
            rag_pipeline.reload_config()

        return BuildResponse(
            success=True,
            message=f"ベクトルDBを構築しました。{total_pairs}件の会話ペアを追加しました。",
            pairs_added=total_pairs,
        )

    except Exception as e:
        return BuildResponse(
            success=False,
            message=f"エラーが発生しました: {str(e)}",
            pairs_added=0,
        )


@app.post("/reload")
async def reload_config():
    """設定を再読み込み"""
    if rag_pipeline:
        rag_pipeline.reload_config()
        return {"status": "reloaded"}
    raise HTTPException(status_code=500, detail="RAGパイプラインが初期化されていません")


@app.get("/stats")
async def stats():
    """統計情報を取得"""
    if not vector_store:
        raise HTTPException(status_code=500, detail="ベクトルストアが初期化されていません")

    return {
        "vector_store_count": vector_store.count(),
        "rag_available": not vector_store.is_empty(),
    }
