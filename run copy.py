# run.py
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.indexer import Indexer

def main():
    print("="*60)
    print("🔍 Knowledge Search - Indexer")
    print("="*60)
    
    # Initialize indexer
    indexer = Indexer()
    
    # Check if path exists
    if not indexer.config.KNOWLEDGE_BASE_PATH.exists():
        print(f"❌ Path not found: {indexer.config.KNOWLEDGE_BASE_PATH}")
        print("\n📝 Please update config.py with the correct path:")
        print(f"   KNOWLEDGE_BASE_PATH = Path('F:/OneDrive/Knowledge_Base')")
        return
    
    print(f"✅ Indexer ready!")
    print(f"📁 Knowledge Base: {indexer.config.KNOWLEDGE_BASE_PATH}")
    print(f"📄 DB Path: {indexer.config.DB_PATH}")
    print(f"🧠 Model: {indexer.config.EMBEDDING_MODEL}")
    
    # Ask if user wants to index
    response = input("\n🔄 Start indexing all files? (y/n): ")
    if response.lower() == 'y':
        indexer.index_all()
    else:
        print("⏸️ Skipped indexing.")

if __name__ == "__main__":
    main()