from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
import uuid
from typing import List, Dict
import numpy as np

class CodeVectorStore:
    def __init__(self, use_memory: bool = True):
        if use_memory:
            self.client = QdrantClient(":memory:")
        else:
            # For persistent storage
            self.client = QdrantClient(host="localhost", port=6333)
        
        self.collection_name = "code_embeddings"
        self._init_collection()
    
    def _init_collection(self):
        try:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=384,  # all-MiniLM-L6-v2 dimension
                    distance=Distance.COSINE
                )
            )
        except:
            # Collection already exists
            pass
    
    def add_code(self, code: str, embedding: np.ndarray, metadata: Dict):
        """Add code snippet to vector store"""
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding.tolist(),
            payload={
                "code": code,
                **metadata
            }
        )
        self.client.upsert(
            collection_name=self.collection_name,
            points=[point]
        )
    
    def search_similar(self, embedding: np.ndarray, limit: int = 5) -> List[Dict]:
        """Search for similar code snippets"""
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=embedding.tolist(),
            limit=limit
        )
        
        return [{
            "code": hit.payload.get("code", ""),
            "score": hit.score,
            "metadata": {k: v for k, v in hit.payload.items() if k != "code"}
        } for hit in results]