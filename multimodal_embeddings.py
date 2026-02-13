from typing import List
import os

import open_clip
import torch
from PIL import Image
from langchain_core.embeddings import Embeddings

class OpenCLIPEmbeddings(Embeddings):
    """
    Multimodal embeddings using OpenCLIP.
    
    This class handles both image and text embeddings.
    - embed_documents: Interprets inputs as file paths to images.
    - embed_query: Interprets input as text.
    """
    
    def __init__(self, model_name: str = "ViT-B-32", pretrained: str = "laion2b_s34b_b79k", device: str = None):
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
            
        print(f"Loading OpenCLIP model: {model_name} ({pretrained}) on {self.device}...")
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained)
        self.model.to(self.device)
        self.model.eval()
        self.tokenizer = open_clip.get_tokenizer(model_name)
        print("Model loaded.")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Embeds a list of inputs using OpenCLIP.
        
        This project uses a unified embedding space for both images and text.
        For each element in `texts`:
        - If the string is a valid file path, it is treated as an image path.
        - Otherwise, it is treated as a raw text string.
        
        Args:
            texts: List of file paths to images.
            
        Returns:
            List of embeddings.
        """
        image_tensors: List[torch.Tensor] = []
        image_indices: List[int] = []
        text_items: List[str] = []
        text_indices: List[int] = []

        # Classify inputs into image paths vs raw text
        for i, item in enumerate(texts):
            try:
                if isinstance(item, str) and os.path.exists(item):
                    # Treat as image path
                    img = Image.open(item).convert("RGB")
                    tensor = self.preprocess(img).unsqueeze(0)
                    image_tensors.append(tensor)
                    image_indices.append(i)
                else:
                    # Treat as plain text
                    text_items.append(str(item))
                    text_indices.append(i)
            except Exception as e:
                print(f"Error processing input {item}: {e}")

        # Prepare container for all embeddings in original order
        results: List[List[float]] = [[0.0] for _ in texts]  # will be overwritten where successful

        # Encode images in a batch if any
        if image_tensors:
            image_input = torch.cat(image_tensors, dim=0).to(self.device)
            with torch.no_grad():
                image_features = self.model.encode_image(image_input)
                image_features /= image_features.norm(dim=-1, keepdim=True)
            image_embs = image_features.cpu().numpy().tolist()
            for idx, emb in zip(image_indices, image_embs):
                results[idx] = emb

        # Encode texts in a batch if any
        if text_items:
            text_tokens = self.tokenizer(text_items).to(self.device)
            with torch.no_grad():
                text_features = self.model.encode_text(text_tokens)
                text_features /= text_features.norm(dim=-1, keepdim=True)
            text_embs = text_features.cpu().numpy().tolist()
            for idx, emb in zip(text_indices, text_embs):
                results[idx] = emb

        # Filter out any positions that failed to embed (still [0.0])
        filtered_results = [emb for emb in results if not (len(emb) == 1 and emb[0] == 0.0)]
        return filtered_results

    def embed_query(self, text: str) -> List[float]:
        """
        Embeds a text query.
        
        Args:
            text: The text to embed.
            
        Returns:
            Embedding vector.
        """
        text_tokens = self.tokenizer([text]).to(self.device)
        
        with torch.no_grad():
            text_features = self.model.encode_text(text_tokens)
            text_features /= text_features.norm(dim=-1, keepdim=True)
            
        return text_features.cpu().numpy()[0].tolist()
