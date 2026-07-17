# tests/test_indexer.py
import sys
import os

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.indexer import Indexer

# Test indexing
indexer = Indexer()
print("✅ Indexer ready!")
print(f"📁 Knowledge Base: {indexer.config.KNOWLEDGE_BASE_PATH}")