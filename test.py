import sys
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print(f"Python: {sys.version}")
print(f"FAISS: {faiss.__version__ if hasattr(faiss, '__version__') else 'installed'}")
print(f"NumPy: {np.__version__}")

# Test embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')
print(f"Embedding dimension: {model.get_sentence_embedding_dimension()}")
print("✅ Setup works!")