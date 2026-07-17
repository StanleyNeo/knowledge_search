# src/indexer.py
import os
import json
import hashlib
import sqlite3
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from tqdm import tqdm

from .config import Config

class Indexer:
    def __init__(self):
        self.config = Config()
        self.model = SentenceTransformer(self.config.EMBEDDING_MODEL)
        self.db_path = self.config.DB_PATH
        self.vector_path = self.config.VECTOR_PATH
        self.index = None
        self.chunk_ids = []
        self._init_db()
        self._load_index()
    
    def _init_db(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id TEXT PRIMARY KEY,
                path TEXT UNIQUE,
                filename TEXT,
                folder TEXT,
                category TEXT,
                source TEXT,
                file_type TEXT,
                size INTEGER,
                modified TEXT,
                content_hash TEXT,
                indexed_at TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                file_id TEXT,
                content TEXT,
                chunk_index INTEGER,
                FOREIGN KEY (file_id) REFERENCES files (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Database initialized")
    
    def _load_index(self):
        """Load FAISS index if it exists"""
        if Path(self.vector_path).exists():
            try:
                self.index = faiss.read_index(self.vector_path)
                # Load chunk IDs
                ids_path = Path(self.vector_path + '.ids')
                if ids_path.exists():
                    import pickle
                    with open(ids_path, 'rb') as f:
                        self.chunk_ids = pickle.load(f)
                print(f"✅ Loaded index: {self.index.ntotal} vectors")
            except Exception as e:
                print(f"⚠️ Could not load index: {e}")
                self.index = None
                self.chunk_ids = []
        else:
            print("ℹ️ No existing index found. Will create new one.")
            self.index = None
            self.chunk_ids = []
    
    def _save_index(self):
        """Save FAISS index and chunk IDs"""
        if self.index is not None and self.index.ntotal > 0:
            # Save FAISS index
            faiss.write_index(self.index, self.vector_path)
            
            # Save chunk IDs
            import pickle
            ids_path = Path(self.vector_path + '.ids')
            with open(ids_path, 'wb') as f:
                pickle.dump(self.chunk_ids, f)
            
            print(f"✅ Saved index: {self.index.ntotal} vectors")
        else:
            print("⚠️ No vectors to save")
    
    def index_all(self):
        """Index all files in knowledge base"""
        base_path = Path(self.config.KNOWLEDGE_BASE_PATH)
        
        if not base_path.exists():
            print(f"❌ Path not found: {base_path}")
            return
        
        # Find all supported files
        files = []
        for ext in self.config.FILE_EXTENSIONS:
            pattern = f"**/*{ext}"
            found = list(base_path.glob(pattern))
            files.extend(found)
        
        print(f"📄 Found {len(files)} files")
        
        if not files:
            print("⚠️ No files found to index")
            return
        
        # Process each file
        all_chunks = []
        all_metadata = []
        file_ids = []
        
        for file_path in tqdm(files, desc="Indexing"):
            result = self._index_file(file_path)
            if result:
                chunks, metadata = result
                all_chunks.extend(chunks)
                all_metadata.extend(metadata)
                file_ids.append(metadata[0]['file_id'] if metadata else None)
        
        if not all_chunks:
            print("⚠️ No content extracted from files")
            return
        
        print(f"🧩 Created {len(all_chunks)} chunks")
        
        # Generate embeddings
        print("🧮 Generating embeddings...")
        embeddings = self.model.encode(all_chunks, show_progress_bar=True)
        embeddings = np.array(embeddings).astype('float32')
        
        # Create or update FAISS index
        if self.index is None:
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dimension)  # Inner product for similarity
            print(f"📐 Created new index with dimension: {dimension}")
        
        # Add embeddings to index
        self.index.add(embeddings)
        
        # Store chunk IDs
        for meta in all_metadata:
            self.chunk_ids.append(meta['id'])
        
        # Save index
        self._save_index()
        
        print(f"✅ Indexing complete! Total vectors: {self.index.ntotal}")
    
    def _index_file(self, file_path: Path):
        """Index a single file - returns chunks and metadata"""
        # Read content
        content = self._read_file(file_path)
        if not content:
            return None
        
        # Generate file ID
        file_id = hashlib.md5(str(file_path).encode()).hexdigest()[:16]
        
        # Detect category
        category = self._detect_category(file_path)
        
        # Save file metadata to database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO files (id, path, filename, folder, category, file_type, size, modified, indexed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            file_id,
            str(file_path),
            file_path.name,
            str(file_path.parent),
            category,
            file_path.suffix.lower(),
            file_path.stat().st_size,
            datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
            datetime.now().isoformat()
        ))
        
        conn.commit()
        
        # Chunk content
        chunks = self._chunk_text(content)
        
        # Store chunks in database and prepare for embedding
        chunk_data = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{file_id}_{i}"
            
            cursor.execute('''
                INSERT OR REPLACE INTO chunks (id, file_id, content, chunk_index)
                VALUES (?, ?, ?, ?)
            ''', (chunk_id, file_id, chunk, i))
            
            chunk_data.append({
                'id': chunk_id,
                'file_id': file_id,
                'content': chunk,
                'chunk_index': i
            })
        
        conn.commit()
        conn.close()
        
        # Return chunks for embedding
        return [chunk['content'] for chunk in chunk_data], chunk_data
    
    def _read_file(self, file_path: Path) -> str:
        """Read file content - supports multiple formats"""
        ext = file_path.suffix.lower()
        
        try:
            if ext in ['.txt', '.md']:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
            
            elif ext == '.json':
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    data = json.load(f)
                    return json.dumps(data, indent=2)
            
            elif ext == '.pdf':
                import PyPDF2
                text = ""
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                return text
            
            elif ext == '.docx':
                import docx2txt
                return docx2txt.process(str(file_path))
            
            elif ext == '.html':
                from bs4 import BeautifulSoup
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')
                    return soup.get_text()
            
            elif ext == '.ipynb':
                import nbformat
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    notebook = nbformat.read(f, as_version=4)
                    text = ""
                    for cell in notebook.cells:
                        if cell.cell_type == 'markdown':
                            text += cell.source + "\n"
                        elif cell.cell_type == 'code':
                            text += cell.source + "\n"
                    return text
            
            elif ext == '.csv':
                import csv
                text = ""
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    reader = csv.reader(f)
                    for row in reader:
                        text += " ".join(row) + "\n"
                return text
            
        except Exception as e:
            print(f"⚠️ Error reading {file_path}: {e}")
        
        return ""
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Chunk text for embedding"""
        words = text.split()
        chunks = []
        if len(words) <= chunk_size:
            return [text]
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks
    
    def _detect_category(self, file_path: Path) -> str:
        """Detect category from folder path"""
        path_str = str(file_path)
        for key, value in self.config.FOLDER_MAPPING.items():
            if key in path_str:
                return value
        return 'Uncategorized'

# Test
if __name__ == "__main__":
    indexer = Indexer()
    indexer.index_all()