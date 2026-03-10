import os
import glob
from tqdm import tqdm
from langchain_chroma import Chroma
from langchain_core.documents import Document
from multimodal_embeddings import OpenCLIPEmbeddings

# Configuration
DATASET_ROOT = r"E:\Computer\Projects\anomaly_detection\mvtec_anomaly_detection"
PERSIST_DIRECTORY = r"E:\Computer\Projects\anomaly_detection\rag_setup\chroma_db"
COLLECTION_NAME = "mvtec_anomaly_detection"
BATCH_SIZE = 32

def load_image_paths(root_dir):
    """
    Traverse the directory and collect image paths with metadata.
    """
    documents = []
    
    # Supported image extensions
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.tiff', '*.bmp']
    
    # Walk through the directory
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if any(file.lower().endswith(ext.replace('*', '')) for ext in image_extensions):
                file_path = os.path.join(root, file)
                
                # Extract metadata from path
                # Expected structure: .../mvtec_anomaly_detection/<category>/<split>/<type>/<filename>
                try:
                    rel_path = os.path.relpath(file_path, root_dir)
                    parts = rel_path.split(os.sep)
                    
                    if len(parts) >= 3:
                        category = parts[0]
                        split = parts[1] # train or test
                        # For train, it's usually just 'good'. For test, it can be 'good' or defect type.
                        if len(parts) >= 4:
                            img_type = parts[2]
                        else:
                            img_type = "unknown"
                            
                        metadata = {
                            "source": rel_path,  # Store the relative path
                            "category": category,
                            "split": split,
                            "type": img_type,
                            "filename": file
                        }
                        
                        # We store the file path as the page_content for the embedding model to pick up
                        # The RAG system will retrieve this path.
                        doc = Document(page_content=file_path, metadata=metadata)
                        documents.append(doc)
                except Exception as e:
                    print(f"Skipping {file_path}: {e}")
                    
    return documents

def main():
    print(f"Scanning dataset at {DATASET_ROOT}...")
    docs = load_image_paths(DATASET_ROOT)
    print(f"Found {len(docs)} images.")
    
    if not docs:
        print("No images found. Exiting.")
        return

    print("Initializing Embedding Model...")
    embedding_function = OpenCLIPEmbeddings()
    
    print(f"Initializing Chroma Vector Store at {PERSIST_DIRECTORY}...")
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_function,
        persist_directory=PERSIST_DIRECTORY
    )
    
    # Process in batches
    total_batches = (len(docs) + BATCH_SIZE - 1) // BATCH_SIZE
    
    print(f"Starting ingestion of {len(docs)} documents in {total_batches} batches...")
    
    for i in tqdm(range(0, len(docs), BATCH_SIZE)):
        batch_docs = docs[i : i + BATCH_SIZE]
        vectorstore.add_documents(batch_docs)
        
    print("Ingestion complete!")

if __name__ == "__main__":
    main()
