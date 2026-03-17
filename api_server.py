from typing import Any, Dict, List, Optional

import os
import tempfile

from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from langchain_core.documents import Document

from rag_service import RagService
from agent_workflow import AnomalyDetectionAgent, format_workflow_result


class SearchRequest(BaseModel):
    query: str = Field(..., description="Text query for semantic retrieval")
    k: int = Field(5, ge=1, le=50, description="Number of results to return")
    threshold: Optional[float] = Field(None, ge=0.0, le=1.0, description="Similarity threshold (0-1)")
    dataset_id: Optional[str] = Field(None, description="Optional dataset filter")


class SearchResultItem(BaseModel):
    page_content: str
    metadata: Dict[str, Any]
    similarity_score: Optional[float] = Field(None, description="Similarity score (0-1)")

    @classmethod
    def from_document(cls, doc: Document, score: Optional[float] = None) -> "SearchResultItem":
        return cls(
            page_content=doc.page_content, 
            metadata=doc.metadata or {},
            similarity_score=score
        )


class SearchResponse(BaseModel):
    results: List[SearchResultItem]


class FeedbackRequest(BaseModel):
    query: str = Field(..., description="Original query text that produced the results")
    chosen: SearchResultItem = Field(..., description="The document the user judged as an excellent match")


class AnalysisResponse(BaseModel):
    retrieval_results: List[SearchResultItem]
    llm_analysis: Dict[str, Any]
    query: str
    total_results: int


class AgentWorkflowResponse(BaseModel):
    """Response from the agentic workflow endpoint"""
    initial_query: str
    image_path: Optional[str]
    rounds: List[Dict[str, Any]]
    final_result: Dict[str, Any]
    confidence_score: float
    workflow_summary: str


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

# Mount the MVTec dataset directory to serve images
app.mount("/images", StaticFiles(directory=r"E:\Computer\Projects\anomaly_detection\mvtec_anomaly_detection"), name="images")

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
    """
    Text-to-image semantic search with similarity scores.
    
    Supports:
    - Similarity threshold filtering
    - Dataset filtering
    """
    service = get_rag_service()
    results_with_scores = service.search_text(
        query=request.query, 
        k=request.k,
        threshold=request.threshold,
        dataset_id=request.dataset_id
    )
    items = [SearchResultItem.from_document(doc, score) for doc, score in results_with_scores]
    return SearchResponse(results=items)


@app.post("/search/image", response_model=SearchResponse, tags=["search"])
async def search_image(
    file: UploadFile = File(...), 
    k: int = 5,
    threshold: Optional[float] = None,
    dataset_id: Optional[str] = None
) -> SearchResponse:
    """
    Image-to-image retrieval endpoint with similarity scores.

    The uploaded image is written to a temporary file so that the existing
    image-path based embedding pipeline can be reused.
    
    Supports:
    - Similarity threshold filtering
    - Dataset filtering
    """
    service = get_rag_service()

    suffix = os.path.splitext(file.filename or "")[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        temp_path = tmp.name
        content = await file.read()
        tmp.write(content)

    try:
        results_with_scores = service.search_image(
            image_path=temp_path, 
            k=k,
            threshold=threshold,
            dataset_id=dataset_id
        )
        items = [SearchResultItem.from_document(doc, score) for doc, score in results_with_scores]
        return SearchResponse(results=items)
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            # Non-fatal cleanup failure
            pass


@app.post("/search/hybrid", response_model=SearchResponse, tags=["search"])
async def search_hybrid(
    query: Optional[str] = None,
    file: Optional[UploadFile] = File(None),
    k: int = 5,
    threshold: Optional[float] = None,
    dataset_id: Optional[str] = None,
    text_weight: float = 0.5
) -> SearchResponse:
    """
    Hybrid retrieval combining text and image search.
    
    Supports:
    - Text-only search (if only query provided)
    - Image-only search (if only file provided)
    - Combined search (if both provided)
    - Configurable text/image weight
    - Similarity threshold filtering
    - Dataset filtering
    """
    if not query and not file:
        raise HTTPException(status_code=400, detail="Either query or file must be provided")
    
    service = get_rag_service()
    temp_path = None
    
    try:
        # Handle image upload if provided
        if file:
            suffix = os.path.splitext(file.filename or "")[1] or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                temp_path = tmp.name
                content = await file.read()
                tmp.write(content)
        
        # Perform hybrid search
        results_with_scores = service.search_hybrid(
            query=query,
            image_path=temp_path,
            k=k,
            threshold=threshold,
            dataset_id=dataset_id,
            text_weight=text_weight
        )
        
        items = [SearchResultItem.from_document(doc, score) for doc, score in results_with_scores]
        return SearchResponse(results=items)
    
    finally:
        # Cleanup temp file
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.post("/search/vectorize", response_model=SearchResponse, tags=["search"])
async def vectorize_and_search(
    query: Optional[str] = None,
    file: Optional[UploadFile] = File(None),
    k: int = 5,
    threshold: Optional[float] = None,
    dataset_id: Optional[str] = None,
    add_to_knowledge_base: bool = False
) -> SearchResponse:
    """
    Vectorize input data (text/image) and perform search.
    Optionally add the input to the knowledge base for future searches.
    
    This endpoint:
    1. Vectorizes the input (text and/or image)
    2. Searches the knowledge base
    3. Optionally adds the input to the knowledge base (if add_to_knowledge_base=True)
    """
    if not query and not file:
        raise HTTPException(status_code=400, detail="Either query or file must be provided")
    
    service = get_rag_service()
    temp_path = None
    
    try:
        # Handle image upload if provided
        if file:
            suffix = os.path.splitext(file.filename or "")[1] or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                temp_path = tmp.name
                content = await file.read()
                tmp.write(content)
        
        # Vectorize and search
        results_with_scores = service.vectorize_and_search(
            query=query,
            image_path=temp_path,
            k=k,
            threshold=threshold,
            dataset_id=dataset_id,
            add_to_knowledge_base=add_to_knowledge_base
        )
        
        items = [SearchResultItem.from_document(doc, score) for doc, score in results_with_scores]
        return SearchResponse(results=items)
    
    finally:
        # Cleanup temp file
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.post("/analyze", response_model=AnalysisResponse, tags=["analysis"])
async def analyze_anomaly(
    query: Optional[str] = None,
    file: Optional[UploadFile] = File(None),
    k: int = 10,
    threshold: Optional[float] = None,
    dataset_id: Optional[str] = None,
    model: str = "qwen3.5-plus"
) -> AnalysisResponse:
    """
    异常检测分析端点：检索相似样本 + LLM 生成判断报告
    
    工作流程：
    1. 执行混合检索（文本/图像）
    2. 将检索结果传递给 LLM
    3. LLM 生成异常类型、严重程度、建议措施等
    
    需要设置环境变量 DASHSCOPE_API_KEY
    """
    if not query and not file:
        raise HTTPException(status_code=400, detail="Either query or file must be provided")
    
    service = get_rag_service()
    temp_path = None
    
    try:
        # Handle image upload if provided
        if file:
            suffix = os.path.splitext(file.filename or "")[1] or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                temp_path = tmp.name
                content = await file.read()
                tmp.write(content)
        
        # 执行分析
        analysis_result = service.analyze_anomaly(
            query=query,
            image_path=temp_path,
            k=k,
            threshold=threshold,
            dataset_id=dataset_id,
            model=model
        )
        
        # Log the analysis for debugging
        print("\n[LLM ANALYSIS REPORT]")
        print(analysis_result["llm_analysis"])
        print("\n")
        
        # 格式化响应
        retrieval_items = [
            SearchResultItem(
                page_content=r["page_content"],
                metadata=r["metadata"],
                similarity_score=r["similarity_score"]
            )
            for r in analysis_result["retrieval_results"]
        ]
        
        return AnalysisResponse(
            retrieval_results=retrieval_items,
            llm_analysis=analysis_result["llm_analysis"],
            query=analysis_result["query"],
            total_results=analysis_result["total_results"]
        )
    
    finally:
        # Cleanup temp file
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.post("/feedback", tags=["feedback"])
def submit_feedback(request: FeedbackRequest) -> Dict[str, str]:
    service = get_rag_service()

    # Reconstruct Document from client-provided data
    chosen_doc = Document(page_content=request.chosen.page_content, metadata=request.chosen.metadata)
    service.record_feedback(query=request.query, chosen_doc=chosen_doc)

    return {"status": "ok"}


@app.post("/agent/workflow", response_model=AgentWorkflowResponse, tags=["agent"])
async def run_agent_workflow(
    query: Optional[str] = None,
    file: Optional[UploadFile] = File(None),
    k: int = 5,
    dataset_id: Optional[str] = None,
    model: str = "qwen3.5-plus"
) -> AgentWorkflowResponse:
    """
    执行智能体工作流进行异常检测。
    
    工作流程：
    1. 初次检索：智能体观察图像/查询，调用搜索
    2. 自我批评：智能体观察返回的Top-1案例
    3. 思考：评估检索结果是否准确
    4. 查询重构：如果不准确，智能体改变策略
    5. 再次检索：使用新查询进行二次搜索
    6. 最终确认：找到匹配度高的案例
    
    通过这种Agentic Workflow，系统能够"锲而不舍"地寻找正确案例，
    而不是仅仅依赖一次概率性的向量计算。
    
    Args:
        query: 可选的文本查询描述
        file: 可选的异常图像文件
        k: 每轮检索返回的结果数
        dataset_id: 可选的数据集过滤
        model: 使用的LLM模型
    
    Returns:
        包含所有检索轮次和最终结果的工作流响应
    """
    if not query and not file:
        raise HTTPException(status_code=400, detail="Either query or file must be provided")
    
    service = get_rag_service()
    temp_path = None
    
    try:
        # Handle image upload if provided
        if file:
            suffix = os.path.splitext(file.filename or "")[1] or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                temp_path = tmp.name
                content = await file.read()
                tmp.write(content)
        
        # Create agent and run workflow
        agent = AnomalyDetectionAgent(rag_service=service, model=model)
        workflow_result = agent.run(
            query=query,
            image_path=temp_path,
            k=k,
            dataset_id=dataset_id
        )
        
        # Format result for response
        formatted = format_workflow_result(workflow_result)
        
        return AgentWorkflowResponse(
            initial_query=formatted["initial_query"],
            image_path=formatted["image_path"],
            rounds=formatted["rounds"],
            final_result=formatted["final_result"],
            confidence_score=formatted["confidence_score"],
            workflow_summary=formatted["workflow_summary"]
        )
    
    finally:
        # Cleanup temp file
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass



