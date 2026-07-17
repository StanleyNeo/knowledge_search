# src/indexer.py
import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import sqlite3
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
    
    def _load_index(self):
        """Load FAISS index"""
        if os.path.exists(self.vector_path):
            self.index = faiss.read_index(self.vector_path)
            print(f"✅ Loaded index: {self.index.ntotal} vectors")
        else:
            self.index = None
            self.chunk_ids = []
    
    def _save_index(self):
        """Save FAISS index"""
        if self.index is not None:
            faiss.write_index(self.index, self.vector_path)
    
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
        
        # Process each file
        for i, file_path in enumerate(tqdm(files, desc="Indexing")):
            self._index_file(file_path)
    
    def _index_file(self, file_path: Path):
        """Index a single file"""
        # Read content
        content = self._read_file(file_path)
        if not content:
            return
        
        # Generate file ID
        file_id = hashlib.md5(str(file_path).encode()).hexdigest()[:16]
        
        # Chunk content
        chunks = self._chunk_text(content)
        
        # Store in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{file_id}_{i}"
            
            cursor.execute('''
                INSERT OR REPLACE INTO chunks (id, file_id, content, chunk_index)
                VALUES (?, ?, ?, ?)
            ''', (chunk_id, file_id, chunk, i))
        
        conn.commit()
        conn.close()
        
        print(f"  ✅ {file_path.name}: {len(chunks)} chunks")
    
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
                        text += page.extract_text() or ""
                return text
            
            elif ext == '.docx':
                import docx2txt
                return docx2txt.process(str(file_path))
            
            elif ext == '.html':
                from bs4 import BeautifulSoup
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')
                    return soup.get_text()
            
            elif ext == '.ipynb':  # Jupyter notebook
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
            
            elif ext == '.mp4':  # Skip video files
                return ""
            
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

# Test
if __name__ == "__main__":
    indexer = Indexer()
    indexer.index_all()