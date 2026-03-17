import os
import glob
from tqdm import tqdm
from langchain_chroma import Chroma
from langchain_core.documents import Document
from multimodal_embeddings import OpenCLIPEmbeddings
from llms import describe_image_anomaly

# Configuration
DATASET_ROOT = r"E:\Computer\Projects\anomaly_detection\mvtec_anomaly_detection"
PERSIST_DIRECTORY = r"E:\Computer\Projects\anomaly_detection\rag_setup\chroma_db"
COLLECTION_NAME = "mvtec_anomaly_detection"
BATCH_SIZE = 8 # Reduced batch size for LMM processing
ENABLE_LMM_ANALYSIS = True # Must be True for description generation

def load_test_anomaly_image_paths(root_dir):
    """
    Traverse the directory and collect image paths with metadata for test anomalies only.
    """
    documents = []
    
    # Supported image extensions
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.tiff', '*.bmp']
    
    print(f"Scanning for test anomalies in {root_dir}...")
    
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
                        
                        # Filtering: Only 'test' split and only anomaly types (not 'good')
                        if split == 'test':
                            if len(parts) >= 4:
                                img_type = parts[2]
                            else:
                                img_type = "unknown"
                            
                            # Skip if type is 'good'
                            if img_type == 'good':
                                continue
                                
                            metadata = {
                                "source": rel_path,
                                "category": category,
                                "split": split,
                                "type": img_type,
                                "filename": file
                            }
                            
                            # Original path as content initially
                            doc = Document(page_content=file_path, metadata=metadata)
                            documents.append(doc)
                except Exception as e:
                    print(f"Skipping {file_path}: {e}")
                    
    return documents

def main():
    print(f"Starting specialized ingestion for TEST ANOMALIES at {DATASET_ROOT}...")
    docs = load_test_anomaly_image_paths(DATASET_ROOT)
    print(f"Found {len(docs)} test anomaly images.")
    
    if not docs:
        print("No test anomaly images found. Exiting.")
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
    
    for i in range(0, len(docs), BATCH_SIZE):
        batch_docs = docs[i : i + BATCH_SIZE]
        
        # LMM analysis is mandatory for this request
        if ENABLE_LMM_ANALYSIS:
            print(f"\nProcessing batch {i//BATCH_SIZE + 1}/{total_batches} with LMM analysis...")
            for doc in tqdm(batch_docs, desc="LMM Analyzing"):
                # Original page_content is the absolute file path
                image_path = doc.page_content
                
                # Get description from LLM
                description = describe_image_anomaly(image_path)
                
                # Update page_content to be the text description
                doc.page_content = description
                doc.metadata["lmm_description"] = description
        
        # Add to vector store
        # This will vectorize the 'description' (page_content) and store it with metadata
        vectorstore.add_documents(batch_docs)
        
    print("Test anomaly ingestion complete!")

if __name__ == "__main__":
    main()
