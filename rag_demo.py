import os
from langchain_chroma import Chroma
from multimodal_embeddings import OpenCLIPEmbeddings

# Configuration
PERSIST_DIRECTORY = r"E:\Computer\Projects\AnomalyDetection\rag_setup\chroma_db"
COLLECTION_NAME = "mvtec_anomaly_detection"

def main():
    print("Initializing RAG System...")
    
    # Initialize Embedding
    embedding_function = OpenCLIPEmbeddings()
    
    # Initialize Vector Store
    if not os.path.exists(PERSIST_DIRECTORY):
        print(f"Error: Vector store not found at {PERSIST_DIRECTORY}. Please run ingest.py first.")
        return

    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_function,
        persist_directory=PERSIST_DIRECTORY
    )
    
    # Create Retriever
    # search_type="similarity" is standard. "mmr" can provide diversity.
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
    
    print("\n=== MVTec Anomaly Detection RAG System ===")
    print("Enter a text description to find relevant images (e.g., 'broken cable', 'bottle with scratch').")
    print("Type 'exit' to quit.\n")
    
    while True:
        query = input("Query: ")
        if query.lower() in ['exit', 'quit', 'q']:
            break
            
        print(f"\nSearching for: '{query}'...")
        
        # Retrieval Step
        results = retriever.invoke(query)
        
        if not results:
            print("No results found.")
            continue
            
        print(f"\nFound {len(results)} relevant images:")
        for i, doc in enumerate(results):
            score = "" # Chroma/LangChain retrieval doesn't always return score in default invoke
            print(f"[{i+1}] {doc.metadata.get('category')} / {doc.metadata.get('type')}")
            print(f"    Path: {doc.page_content}")
            print("-" * 30)
            
        # Generation Step (Placeholder)
        print("\n[RAG Generation Step]")
        print("In a full RAG pipeline, the retrieved images would now be passed to a Vision-Language Model (e.g., GPT-4o, Gemini).")
        print("Example Prompt to VLM: 'Based on these images, describe the anomaly present.'")
        print("-" * 50)

if __name__ == "__main__":
    main()
