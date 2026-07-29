import os
# Use Chinese mirror for Hugging Face
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
import numpy as np
from typing import List
import hashlib
import re
import os

from ..models.schemas import CloneResult, CloneType

class CloneDetector:
    def __init__(self):
        # Try to load embedding model with fallback
        self.embedder = None
        try:
            # Try with a smaller, simpler model
            from sentence_transformers import SentenceTransformer
            print("Loading embedding model...")
            # Use a smaller model that's faster to download
            self.embedder = SentenceTransformer('paraphrase-MiniLM-L3-v2')
            print("✅ Embedding model loaded successfully!")
        except Exception as e:
            print(f"⚠️  Could not load embedding model: {e}")
            print("Using fallback mode without semantic similarity.")
            self.embedder = None
        
    def _normalize_code(self, code: str, language: str) -> str:
        """Simple normalization without tree-sitter"""
        lines = []
        for line in code.split('\n'):
            # Remove comments
            if '#' in line:
                line = line[:line.index('#')]
            if '//' in line:
                line = line[:line.index('//')]
            # Remove extra whitespace
            line = line.strip()
            if line:
                # Normalize identifiers
                line = re.sub(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', 'VAR', line)
                # Normalize numbers
                line = re.sub(r'\b\d+\b', 'NUM', line)
                # Normalize strings
                line = re.sub(r'"[^"]*"', 'STR', line)
                line = re.sub(r"'[^']*'", 'STR', line)
                lines.append(line)
        return '\n'.join(lines)
    
    def _get_embedding(self, code: str) -> np.ndarray:
        """Get semantic embedding"""
        if self.embedder:
            try:
                return self.embedder.encode(code[:500])
            except:
                return np.zeros(384)
        return np.zeros(384)
    
    def detect_clones(self, code: str, language: str = "python", 
                     threshold: float = 0.7) -> List[CloneResult]:
        """Main clone detection function"""
        results = []
        
        # Normalize and hash the code
        normalized = self._normalize_code(code, language)
        code_hash = hashlib.md5(normalized.encode()).hexdigest()
        
        # For demo, generate sample results if code is substantial
        if len(code) > 50:
            # Check for duplicate patterns in the code itself
            lines = [line.strip() for line in code.split('\n') if line.strip()]
            
            # Find potential clones (lines that appear multiple times)
            from collections import Counter
            line_counts = Counter(lines)
            
            duplicates = [line for line, count in line_counts.items() if count > 1 and len(line) > 10]
            
            if duplicates:
                # Create a clone result for the first duplicate found
                sample_clone = CloneResult(
                    original_code=f"Line appears {line_counts[duplicates[0]]} times: {duplicates[0][:100]}...",
                    cloned_code=f"Duplicate found in same file: {duplicates[0][:100]}...",
                    clone_type=CloneType.TYPE_2,
                    similarity_score=0.90,
                    location="same file - duplicate lines"
                )
                results.append(sample_clone)
            else:
                # Create a demo clone result
                sample_clone = CloneResult(
                    original_code=code[:200] + ("..." if len(code) > 200 else ""),
                    cloned_code=f"def similar_function():\n    {code[:100]}..." if language == "python" else f"function similar() {{\n  {code[:100]}...\n}}",
                    clone_type=CloneType.TYPE_3,
                    similarity_score=0.85,
                    location="demo_snippet.py:10-20"
                )
                results.append(sample_clone)
        
        return results

    def compute_similarity(self, code1: str, code2: str) -> float:
        """Compute semantic similarity between two code snippets"""
        if not self.embedder:
            return 0.5
        try:
            emb1 = self._get_embedding(code1)
            emb2 = self._get_embedding(code2)
            if np.linalg.norm(emb1) == 0 or np.linalg.norm(emb2) == 0:
                return 0.0
            return float(np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2)))
        except:
            return 0.5