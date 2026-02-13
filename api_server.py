from typing import Any, Dict, List, Optional

import os
import tempfile

from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from langchain_core.documents import Document

from rag_service import RagService


class SearchRequest(BaseModel):
    query: str = Field(..., description="Text query for semantic retrieval")
    k: int = Field(5, ge=1, le=50, description="Number of results to return")


class SearchResultItem(BaseModel):
    page_content: str
    metadata: Dict[str, Any]

    @classmethod
    def from_document(cls, doc: Document) -> "SearchResultItem":
        return cls(page_content=doc.page_content, metadata=doc.metadata or {})


class SearchResponse(BaseModel):
    results: List[SearchResultItem]


class FeedbackRequest(BaseModel):
    query: str = Field(..., description="Original query text that produced the results")
    chosen: SearchResultItem = Field(..., description="The document the user judged as an excellent match")


app = FastAPI(
    title="Anomaly Detection RAG API",
    description="Backend API for the industrial anomaly detection multimodal RAG system.",
    version="0.1.0",
)

# Allow local frontend dev server (Vite) by default.
# You can tighten this later once deployment domains are known.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_rag_service: Optional[RagService] = None


def get_rag_service() -> RagService:
    global _rag_service
    if _rag_service is None:
        try:
            _rag_service = RagService()
        except RuntimeError as exc:
            # Surface a clear error if the vector store is missing
            raise HTTPException(status_code=500, detail=str(exc))
    return _rag_service


@app.get("/health", tags=["system"])
def health_check() -> Dict[str, str]:
    # Basic check plus vector store existence
    ok = os.path.exists(get_rag_service().persist_directory)
    return {"status": "ok" if ok else "missing_vector_store"}


@app.post("/search/text", response_model=SearchResponse, tags=["search"])
def search_text(request: SearchRequest) -> SearchResponse:
    service = get_rag_service()
    docs = service.search_text(query=request.query, k=request.k)
    items = [SearchResultItem.from_document(doc) for doc in docs]
    return SearchResponse(results=items)


@app.post("/search/image", response_model=SearchResponse, tags=["search"])
async def search_image(file: UploadFile = File(...), k: int = 5) -> SearchResponse:
    """
    Image-to-image retrieval endpoint.

    The uploaded image is written to a temporary file so that the existing
    image-path based embedding pipeline can be reused.
    """
    service = get_rag_service()

    suffix = os.path.splitext(file.filename or "")[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        temp_path = tmp.name
        content = await file.read()
        tmp.write(content)

    try:
        docs = service.search_image(image_path=temp_path, k=k)
        items = [SearchResultItem.from_document(doc) for doc in docs]
        return SearchResponse(results=items)
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            # Non-fatal cleanup failure
            pass


@app.post("/feedback", tags=["feedback"])
def submit_feedback(request: FeedbackRequest) -> Dict[str, str]:
    service = get_rag_service()

    # Reconstruct Document from client-provided data
    chosen_doc = Document(page_content=request.chosen.page_content, metadata=request.chosen.metadata)
    service.record_feedback(query=request.query, chosen_doc=chosen_doc)

    return {"status": "ok"}


