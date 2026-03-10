from typing import List, Optional, Tuple, Dict, Any

import os

from langchain_chroma import Chroma
from langchain_core.documents import Document

from multimodal_embeddings import OpenCLIPEmbeddings
from llms import generate_anomaly_analysis


# NOTE:
# For now we follow the existing pattern and keep paths as constants.
# These can be moved to environment variables/config later.
PERSIST_DIRECTORY = r"E:\Computer\Projects\anomaly_detection\rag_setup\chroma_db"
COLLECTION_NAME = "mvtec_anomaly_detection"


class RagService:
    """
    Thin service layer around the Chroma vector store and OpenCLIP embeddings.

    Responsibilities:
    - Initialize the embedding model and vector store
    - Provide text-based retrieval APIs
    - Record "excellent" results back into the knowledge base (Self-RAG feedback)
    """

    def __init__(self, persist_directory: Optional[str] = None, collection_name: Optional[str] = None) -> None:
        self.persist_directory = persist_directory or PERSIST_DIRECTORY
        self.collection_name = collection_name or COLLECTION_NAME

        if not os.path.exists(self.persist_directory):
            raise RuntimeError(
                f"Vector store not found at {self.persist_directory}. "
                "Please run ingest.py first to build the initial index."
            )

        # Initialize embedding model and vector store
        self._embedding = OpenCLIPEmbeddings()
        self._vectorstore = Chroma(
            collection_name=self.collection_name,
            embedding_function=self._embedding,
            persist_directory=self.persist_directory,
        )

        # Default retriever configuration; can be extended later (e.g., mmr, score threshold)
        self._retriever = self._vectorstore.as_retriever(search_kwargs={"k": 5})

    # -------------------------------------------------------------------------
    # Retrieval
    # -------------------------------------------------------------------------
    def search_text(self, query: str, k: int = 5, threshold: Optional[float] = None, 
                    dataset_id: Optional[str] = None) -> List[Tuple[Document, float]]:
        """
        Perform text-to-image (and text) retrieval with similarity scores.

        Args:
            query: Natural language query.
            k: Number of results to return.
            threshold: Optional similarity threshold (0-1). Results below this are filtered.
            dataset_id: Optional dataset filter (e.g., "mvtec").

        Returns:
            List of (Document, similarity_score) tuples.
        """
        # Use similarity_search_with_score for score information
        results_with_scores = self._vectorstore.similarity_search_with_score(query, k=k)
        
        # Filter by threshold if provided
        if threshold is not None:
            results_with_scores = [(doc, score) for doc, score in results_with_scores if score >= threshold]
        
        # Filter by dataset if provided
        if dataset_id:
            results_with_scores = [
                (doc, score) for doc, score in results_with_scores 
                if doc.metadata.get("category", "").startswith(dataset_id)
            ]
        
        return results_with_scores

    # -------------------------------------------------------------------------
    # LLM Analysis
    # -------------------------------------------------------------------------
    def analyze_anomaly(self, query: Optional[str] = None, image_path: Optional[str] = None,
                       k: int = 5, threshold: Optional[float] = None,
                       dataset_id: Optional[str] = None,
                       model: str = "qwen-turbo-latest") -> Dict[str, Any]:
        """
        使用 LLM 分析异常检测结果并生成判断报告。
        
        Args:
            query: 文本查询描述
            image_path: 图像路径
            k: 检索结果数量
            threshold: 相似度阈值
            dataset_id: 数据集过滤
            model: LLM 模型名称
        
        Returns:
            包含检索结果和 LLM 分析的字典
        """
        # 执行混合检索
        results_with_scores = self.search_hybrid(
            query=query,
            image_path=image_path,
            k=k,
            threshold=threshold,
            dataset_id=dataset_id
        )
        
        # 格式化检索结果为 LLM 输入
        formatted_results = []
        for doc, score in results_with_scores:
            formatted_results.append({
                "page_content": doc.page_content,
                "metadata": doc.metadata,
                "similarity_score": score
            })
        
        # 构建查询描述
        query_description = query or f"图像检索: {image_path}"
        
        # 调用 LLM 生成分析
        llm_analysis = generate_anomaly_analysis(
            query=query_description,
            retrieval_results=formatted_results,
            model=model
        )
        
        # 返回完整结果
        return {
            "retrieval_results": formatted_results,
            "llm_analysis": llm_analysis,
            "query": query_description,
            "total_results": len(formatted_results)
        }

    def search_hybrid(self, query: Optional[str] = None, image_path: Optional[str] = None,
                     k: int = 5, threshold: Optional[float] = None, 
                     dataset_id: Optional[str] = None,
                     text_weight: float = 0.5) -> List[Tuple[Document, float]]:
        """
        Perform hybrid retrieval combining text and image search.

        Args:
            query: Optional text query.
            image_path: Optional image path.
            k: Number of results to return.
            threshold: Optional similarity threshold.
            dataset_id: Optional dataset filter.
            text_weight: Weight for text results (0-1), image weight = 1 - text_weight.

        Returns:
            List of (Document, similarity_score) tuples, sorted by weighted score.
        """
        if not query and not image_path:
            return []
        
        all_results = {}  # {source: (doc, weighted_score)}
        
        # Text search
        if query:
            text_results = self.search_text(query, k=k, threshold=threshold, dataset_id=dataset_id)
            for doc, score in text_results:
                source = doc.metadata.get("source", doc.page_content)
                weighted_score = score * text_weight
                if source in all_results:
                    # Combine scores if document appears in both searches
                    all_results[source] = (doc, all_results[source][1] + weighted_score)
                else:
                    all_results[source] = (doc, weighted_score)
        
        # Image search
        if image_path:
            image_weight = 1.0 - text_weight
            image_results = self.search_image(image_path, k=k, threshold=threshold, dataset_id=dataset_id)
            for doc, score in image_results:
                source = doc.metadata.get("source", doc.page_content)
                weighted_score = score * image_weight
                if source in all_results:
                    # Combine scores if document appears in both searches
                    all_results[source] = (doc, all_results[source][1] + weighted_score)
                else:
                    all_results[source] = (doc, weighted_score)
        
        # Sort by weighted score (descending) and return top k
        sorted_results = sorted(all_results.values(), key=lambda x: x[1], reverse=True)
        return sorted_results[:k]

    def vectorize_and_search(self, query: Optional[str] = None, image_path: Optional[str] = None,
                            k: int = 5, threshold: Optional[float] = None,
                            dataset_id: Optional[str] = None,
                            add_to_knowledge_base: bool = False) -> List[Tuple[Document, float]]:
        """
        Vectorize input data (text/image) and perform search.
        Optionally add the input to the knowledge base.

        Args:
            query: Optional text query to vectorize.
            image_path: Optional image path to vectorize.
            k: Number of results to return.
            threshold: Optional similarity threshold.
            dataset_id: Optional dataset filter.
            add_to_knowledge_base: If True, add input to knowledge base after search.

        Returns:
            List of (Document, similarity_score) tuples.
        """
        # Perform hybrid search
        results = self.search_hybrid(
            query=query,
            image_path=image_path,
            k=k,
            threshold=threshold,
            dataset_id=dataset_id
        )
        
        # Optionally add to knowledge base
        if add_to_knowledge_base and results:
            # Use the top result's metadata as template
            top_doc = results[0][0]
            metadata = {
                "source_type": "user_input",
                "input_query": query or "",
                "input_image": image_path or "",
                "category": top_doc.metadata.get("category", "unknown"),
                "type": top_doc.metadata.get("type", "unknown"),
            }
            
            # Create document for the input
            content = query if query else image_path
            input_doc = Document(page_content=content, metadata=metadata)
            self._vectorstore.add_documents([input_doc])
        
        return results

    def search_image(self, image_path: str, k: int = 5, threshold: Optional[float] = None,
                     dataset_id: Optional[str] = None) -> List[Tuple[Document, float]]:
        """
        Perform image-to-image retrieval given a local image path with similarity scores.

        This computes the image embedding with OpenCLIP and then queries
        the underlying vector store by vector.

        Args:
            image_path: Path to an image on disk.
            k: Number of results to return.
            threshold: Optional similarity threshold (0-1). Results below this are filtered.
            dataset_id: Optional dataset filter.

        Returns:
            List of (Document, similarity_score) tuples.
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image path does not exist: {image_path}")

        embeddings = self._embedding.embed_documents([image_path])
        if not embeddings:
            return []

        embedding_vector = embeddings[0]
        results_with_scores = self._vectorstore.similarity_search_by_vector_with_relevance_scores(
            embedding=embedding_vector,
            k=k,
        )
        
        # Filter by threshold if provided
        if threshold is not None:
            results_with_scores = [(doc, score) for doc, score in results_with_scores if score >= threshold]
        
        # Filter by dataset if provided
        if dataset_id:
            results_with_scores = [
                (doc, score) for doc, score in results_with_scores 
                if doc.metadata.get("category", "").startswith(dataset_id)
            ]
        
        return results_with_scores

    # -------------------------------------------------------------------------
    # Self-RAG feedback
    # -------------------------------------------------------------------------
    def record_feedback(self, query: str, chosen_doc: Document) -> None:
        """
        Record a positively judged retrieval result back into the vector store.

        This implements the Self-RAG style "knowledge base self-improvement":
        - The original user query is stored as a new text document.
        - We inherit key metadata from the chosen document (category, type, etc.).

        Args:
            query: The original user query string (text or description).
            chosen_doc: The document that the user judged as an excellent match.
        """
        # Start with inherited metadata from the chosen document
        inherited_meta = dict(chosen_doc.metadata or {})

        # Enrich with feedback-specific fields
        inherited_meta.update(
            {
                "source_type": "feedback",
                "feedback_original_source": chosen_doc.metadata.get("source"),
                "feedback_label_category": chosen_doc.metadata.get("category"),
                "feedback_label_type": chosen_doc.metadata.get("type"),
            }
        )

        feedback_doc = Document(page_content=query, metadata=inherited_meta)
        # We use add_documents so that the new item participates in future retrievals.
        self._vectorstore.add_documents([feedback_doc])

