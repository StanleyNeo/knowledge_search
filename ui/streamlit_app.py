# ui/streamlit_app.py
import streamlit as st
import sys
import os
import sqlite3
import requests
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.search import SearchEngine
from src.config import Config

# Page config
st.set_page_config(
    page_title="Personal Knowledge Search",
    page_icon="🔍",
    layout="wide"
)

# Initialize search engine
@st.cache_resource
def init_search():
    return SearchEngine()

search_engine = init_search()

# ============================================================================
# LLM SUMMARIZATION (DeepSeek 1.5B via Ollama)
# ============================================================================

def summarize_with_llm(text: str, max_length: int = 150) -> str:
    """Summarize text using DeepSeek 1.5B via Ollama"""
    try:
        # Prepare prompt
        prompt = f"""Please provide a concise summary of the following text in 2-3 sentences. Focus on the key points.

Text:
{text[:2000]}

Summary:"""
        
        # Call Ollama API
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "deepseek-r1:1.5b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "num_predict": max_length
                }
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get('response', 'No summary generated').strip()
        else:
            return "⚠️ LLM service unavailable. Check if Ollama is running."
            
    except requests.exceptions.Timeout:
        return "⏱️ Summary took too long. Try again or use smaller text."
    except Exception as e:
        return f"⚠️ Error: {str(e)}"

# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.title("🔍 Knowledge Search")
    st.caption(f"📁 {Config.KNOWLEDGE_BASE_PATH}")
    
    st.divider()
    
    # Statistics
    st.subheader("📊 Stats")
    conn = sqlite3.connect(Config.DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM chunks')
    total_chunks = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM files')
    total_files = cursor.fetchone()[0]
    conn.close()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Files", total_files)
    with col2:
        st.metric("Chunks", total_chunks)
    
    st.divider()
    
    # LLM Status
    st.subheader("🤖 AI Features")
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            models = response.json().get('models', [])
            model_names = [m['name'] for m in models]
            if 'deepseek-r1:1.5b' in model_names:
                st.success("✅ LLM Ready (1.5B)")
            else:
                st.warning("⚠️ Download deepseek-r1:1.5b")
        else:
            st.error("❌ Ollama not running")
    except:
        st.error("❌ Ollama not running")

# ============================================================================
# MAIN UI
# ============================================================================

st.title("🔍 Personal Knowledge Search")

# Search input
query = st.text_input("What are you looking for?", placeholder="e.g., neural networks, logistic regression, Adam optimizer...")

col1, col2, col3 = st.columns([2, 1, 1])
with col2:
    search_type = st.selectbox("Search type", ["Semantic", "Keyword"])
with col3:
    top_k = st.slider("Results", 3, 10, 5)

# Search button
search_clicked = st.button("🔍 Search", type="primary")

if query or search_clicked:
    with st.spinner("Searching..."):
        if search_type == "Semantic":
            results = search_engine.search(query, top_k=top_k)
        else:
            keyword_results = search_engine.search_by_keyword(query)
            results = [{
                'content': 'Keyword match found',
                'filename': r['filename'],
                'folder': r['folder'],
                'category': r['category'],
                'similarity': 1.0
            } for r in keyword_results]
    
    if not results:
        st.info("No results found. Try a different query.")
    else:
        st.subheader(f"📚 Found {len(results)} results")
        
        for i, result in enumerate(results):
            with st.expander(f"📄 {i+1}. {result['filename']} - Score: {result.get('similarity', 'N/A'):.3f}"):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**📁 Folder:** `{result['folder']}`")
                    st.markdown(f"**🏷️ Category:** {result.get('category', 'Uncategorized')}")
                    if 'similarity' in result:
                        st.markdown(f"**📊 Score:** {result['similarity']:.3f}")
                
                with col2:
                    # AI Summarize Button
                    if st.button(f"🤖 Summarize", key=f"summarize_{i}"):
                        with st.spinner("🧠 Generating summary..."):
                            summary = summarize_with_llm(result.get('content', ''))
                            st.session_state[f"summary_{i}"] = summary
                
                # Show summary if available
                if f"summary_{i}" in st.session_state:
                    st.success("🤖 **AI Summary:**")
                    st.info(st.session_state[f"summary_{i}"])
                
                st.markdown("**📝 Preview:**")
                preview = result.get('content', '')[:500]
                st.text(preview + ("..." if len(result.get('content', '')) > 500 else ""))

# Footer
st.divider()
st.caption("🔍 Search your personal knowledge base • 💡 Try: 'neural networks', 'logistic regression'")
st.caption("🤖 Click 'Summarize' on any result to get AI-generated summary (DeepSeek 1.5B)")