# MVTec Anomaly Detection RAG System

This project implements a Retrieval-Augmented Generation (RAG) pipeline for the MVTec Anomaly Detection dataset using LangChain and OpenCLIP.

## Features

- **Multimodal Embedding**: Uses OpenCLIP (ViT-B-32) to embed both images and text into a shared vector space.
- **Vector Database**: Stores image embeddings in ChromaDB for fast retrieval.
- **RAG/Retrieval**: Allows searching for images using natural language queries (e.g., "bent cable", "scratch on bottle").

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### 1. Ingest Data
Convert the dataset into vectors and store them in the database.

```bash
python ingest.py
```
*Note: This process may take some time depending on your GPU/CPU and dataset size.*

### 2. Run Retrieval Demo
Search the dataset using text queries.

```bash
python rag_demo.py
```

## Project Structure

- `multimodal_embeddings.py`: Custom LangChain embedding class using OpenCLIP.
- `ingest.py`: Script to scan the dataset, generate embeddings, and save to ChromaDB.
- `rag_demo.py`: Interactive script for text-to-image retrieval.
- `requirements.txt`: Python dependencies.
