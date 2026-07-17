# ui/search_cli.py
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.search import SearchEngine
from src.config import Config

class SearchCLI:
    def __init__(self):
        self.engine = SearchEngine()
        self.config = Config()
    
    def run(self):
        print("="*60)
        print("🔍 Personal Knowledge Search")
        print("="*60)
        print(f"📁 Knowledge Base: {self.config.KNOWLEDGE_BASE_PATH}")
        print("\nCommands:")
        print("  /s <query>    - Semantic search (AI-powered)")
        print("  /k <query>    - Keyword search (exact match)")
        print("  /stats        - Show database statistics")
        print("  /help         - Show this help")
        print("  /exit         - Quit")
        print("-"*60)
        
        while True:
            try:
                user_input = input("\n❓ You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['/exit', '/quit', 'exit', 'quit']:
                    print("👋 Goodbye!")
                    break
                
                if user_input.lower() == '/help':
                    self._show_help()
                    continue
                
                if user_input.lower() == '/stats':
                    self._show_stats()
                    continue
                
                if user_input.startswith('/s '):
                    query = user_input[3:].strip()
                    self._semantic_search(query)
                    continue
                
                if user_input.startswith('/k '):
                    query = user_input[3:].strip()
                    self._keyword_search(query)
                    continue
                
                # Default: semantic search
                self._semantic_search(user_input)
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"⚠️ Error: {e}")
    
    def _semantic_search(self, query: str):
        """Perform semantic search"""
        print(f"\n🔍 Semantic Search: '{query}'")
        print("-"*40)
        
        results = self.engine.search(query, top_k=5)
        
        if not results:
            print("  No results found. Try adding more documents.")
            return
        
        for i, result in enumerate(results, 1):
            print(f"\n📄 {i}. {result['filename']}")
            print(f"   📁 {result['folder']}")
            print(f"   🏷️  Category: {result['category']}")
            print(f"   📊 Similarity: {result['similarity']:.3f}")
            print(f"   📝 Preview: {result['content'][:200]}...")
    
    def _keyword_search(self, query: str):
        """Perform keyword search"""
        print(f"\n🔍 Keyword Search: '{query}'")
        print("-"*40)
        
        results = self.engine.search_by_keyword(query)
        
        if not results:
            print("  No results found.")
            return
        
        for i, result in enumerate(results, 1):
            print(f"\n📄 {i}. {result['filename']}")
            print(f"   📁 {result['folder']}")
            print(f"   🏷️  Category: {result['category']}")
    
    def _show_stats(self):
        """Show database statistics"""
        import sqlite3
        
        conn = sqlite3.connect(self.config.DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM files')
        total_files = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM chunks')
        total_chunks = cursor.fetchone()[0]
        
        cursor.execute('SELECT category, COUNT(*) FROM files GROUP BY category')
        categories = cursor.fetchall()
        
        conn.close()
        
        print("\n📊 Database Statistics")
        print("-"*40)
        print(f"Total Files: {total_files}")
        print(f"Total Chunks: {total_chunks}")
        print("\nCategories:")
        for cat, count in categories:
            print(f"  {cat}: {count}")
    
    def _show_help(self):
        """Show help"""
        print("\n📖 Help")
        print("-"*40)
        print("/s <query>    - Semantic search (AI-powered, finds meaning)")
        print("/k <query>    - Keyword search (exact word match)")
        print("/stats        - Show database statistics")
        print("/help         - Show this help")
        print("/exit         - Quit")
        print("\nExample queries:")
        print("  /s Singapore")
        print("  /k test_file")
        print("  What is machine learning?  (defaults to semantic search)")

if __name__ == "__main__":
    cli = SearchCLI()
    cli.run()