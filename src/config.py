# src/config.py
import os
from pathlib import Path

class Config:
    # Your OneDrive Knowledge Base path
    # On your system, this is in F:\ drive
    KNOWLEDGE_BASE_PATH = Path("K:\OneDrive - Ecom Evershine\Knowledge_Base")  # Adjust if needed
    
    # Or if using OneDrive synced to C:
    # KNOWLEDGE_BASE_PATH = Path.home() / "OneDrive" / "Knowledge_Base"
    
    # Database and vector paths (in project folder)
    DB_PATH = "knowledge.db"
    VECTOR_PATH = "vectors.faiss"
    
    # Embedding model
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"
    
    # File extensions to scan
    FILE_EXTENSIONS = ['.txt', '.md', '.json', '.pdf', '.docx', '.html', '.csv', '.ipynb']
    
    # Auto-tagging mapping
    FOLDER_MAPPING = {
        'AI_Machine_Learning': 'AI/ML',
        'Software_Development': 'Software',
        'Forex_Trading': 'Forex',
        'Personal_Finance': 'Finance',
        'Investments': 'Investment',
        'ChatGPT': 'ChatGPT_Export',
        'DeepSeek': 'DeepSeek_Export',
        'Qwen': 'Qwen_Export',
        'Kimi': 'Kimi_Export',
    }