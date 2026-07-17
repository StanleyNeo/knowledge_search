# run.py
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.indexer import Indexer
from src.search import SearchEngine

def main():
    print("="*60)
    print("🔍 Knowledge Search")
    print("="*60)
    
    while True:
        print("\nChoose an option:")
        print("  1. Index/Rebuild database")
        print("  2. Search knowledge base")
        print("  3. Exit")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            indexer = Indexer()
            if not indexer.config.KNOWLEDGE_BASE_PATH.exists():
                print(f"❌ Path not found: {indexer.config.KNOWLEDGE_BASE_PATH}")
                continue
            
            print(f"📁 Knowledge Base: {indexer.config.KNOWLEDGE_BASE_PATH}")
            response = input("\n🔄 Index all files? (y/n): ")
            if response.lower() == 'y':
                indexer.index_all()
                print("✅ Indexing complete!")
        
        elif choice == '2':
            # Import and run CLI
            from ui.search_cli import SearchCLI
            cli = SearchCLI()
            cli.run()
        
        elif choice == '3':
            print("👋 Goodbye!")
            break
        
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")

if __name__ == "__main__":
    main()