from typing import List, Optional

import os

from langchain_chroma import Chroma
from langchain_core.documents import Document

from multimodal_embeddings import OpenCLIPEmbeddings


# NOTE:
# For now we follow the existing pattern and keep paths as constants.
# These can be moved to environment variables/config later.
PERSIST_DIRECTORY = r"E:\Computer\Projects\AnomalyDetection\rag_setup\chroma_db"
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
    def search_text(self, query: str, k: int = 5) -> List[Document]:
        """
        Perform text-to-image (and text) retrieval.

        Args:
            query: Natural language query.
            k: Number of results to return.
        """
        self._retriever.search_kwargs["k"] = k
        results: List[Document] = self._retriever.invoke(query)
        return results

    def search_image(self, image_path: str, k: int = 5) -> List[Document]:
        """
        Perform image-to-image retrieval given a local image path.

        This computes the image embedding with OpenCLIP and then queries
        the underlying vector store by vector.

        Args:
            image_path: Path to an image on disk.
            k: Number of results to return.
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image path does not exist: {image_path}")

        embeddings = self._embedding.embed_documents([image_path])
        if not embeddings:
            return []

        embedding_vector = embeddings[0]
        results: List[Document] = self._vectorstore.similarity_search_by_vector(
            embedding=embedding_vector,
            k=k,
        )
        return results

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

