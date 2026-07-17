# src/search.py
import sqlite3
import pickle
import numpy as np
import faiss
from pathlib import Path
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer

from .config import Config

class SearchEngine:
    def __init__(self):
        self.config = Config()
        self.model = SentenceTransformer(self.config.EMBEDDING_MODEL)
        self.db_path = self.config.DB_PATH
        self.vector_path = self.config.VECTOR_PATH
        self.index = None
        self.chunk_ids = []
        self._load_index()
    
    def _load_index(self):
        """Load FAISS index and chunk IDs"""
        if Path(self.vector_path).exists():
            try:
                self.index = faiss.read_index(self.vector_path)
                ids_path = Path(self.vector_path + '.ids')
                if ids_path.exists():
                    with open(ids_path, 'rb') as f:
                        self.chunk_ids = pickle.load(f)
                print(f"✅ Loaded index: {self.index.ntotal} vectors")
                print(f"   Loaded {len(self.chunk_ids)} chunk IDs")
            except Exception as e:
                print(f"⚠️ Could not load index: {e}")
                self.index = None
                self.chunk_ids = []
        else:
            print("⚠️ No index found. Please run indexer first.")
            self.index = None
            self.chunk_ids = []
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar content"""
        if self.index is None or self.index.ntotal == 0:
            print("⚠️ Index is empty or not loaded")
            return []
        
        if len(self.chunk_ids) == 0:
            print("⚠️ No chunk IDs loaded")
            return []
        
        # Generate query embedding
        query_embedding = self.model.encode([query])
        query_embedding = np.array(query_embedding).astype('float32')
        
        # Search
        k = min(top_k, self.index.ntotal)
        similarities, indices = self.index.search(query_embedding, k)
        
        results = []
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for sim, idx in zip(similarities[0], indices[0]):
            if idx < len(self.chunk_ids):
                chunk_id = self.chunk_ids[idx]
                
                # Get chunk from database
                cursor.execute('''
                    SELECT chunks.content, chunks.file_id, files.filename, files.folder, files.category
                    FROM chunks
                    JOIN files ON chunks.file_id = files.id
                    WHERE chunks.id = ?
                ''', (chunk_id,))
                
                row = cursor.fetchone()
                if row:
                    results.append({
                        'content': row[0],
                        'file_id': row[1],
                        'filename': row[2],
                        'folder': row[3],
                        'category': row[4],
                        'similarity': float(sim)
                    })
        
        conn.close()
        return results
    
    def search_by_keyword(self, query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search by keyword (SQL LIKE)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        sql = '''
            SELECT DISTINCT files.filename, files.folder, files.category, files.path
            FROM files
            WHERE files.filename LIKE ? OR files.folder LIKE ?
        '''
        params = [f'%{query}%', f'%{query}%']
        
        if category:
            sql += ' AND files.category = ?'
            params.append(category)
        
        cursor.execute(sql, params)
        results = cursor.fetchall()
        conn.close()
        
        return [{
            'filename': row[0],
            'folder': row[1],
            'category': row[2],
            'path': row[3]
        } for row in results]

# Test
if __name__ == "__main__":
    engine = SearchEngine()
    
    # Test search
    test_queries = [
        "neural networks",
        "logistic regression",
        "Boston housing"
    ]
    
    for query in test_queries:
        print(f"\n🔍 Searching: '{query}'")
        results = engine.search(query, top_k=3)
        
        if results:
            for i, result in enumerate(results, 1):
                print(f"  {i}. {result['filename']} ({result['category']})")
                print(f"     Score: {result['similarity']:.3f}")
                print(f"     Preview: {result['content'][:100]}...")
        else:
            print("  No results found")