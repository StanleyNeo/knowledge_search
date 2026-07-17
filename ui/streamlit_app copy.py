import streamlit as st
import sys
import os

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

# Sidebar
with st.sidebar:
    st.title("🔍 Knowledge Search")
    st.caption(f"📁 {Config.KNOWLEDGE_BASE_PATH}")
    
    st.divider()
    
    # Statistics
    st.subheader("📊 Stats")
    import sqlite3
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

# Main UI
st.title("🔍 Personal Knowledge Search")

# Search input
query = st.text_input("What are you looking for?", placeholder="e.g., neural networks, logistic regression, Adam optimizer...")

col1, col2, col3 = st.columns([2, 1, 1])
with col2:
    search_type = st.selectbox("Search type", ["Semantic", "Keyword"])
with col3:
    top_k = st.slider("Results", 3, 10, 5)

if query:
    with st.spinner("Searching..."):
        if search_type == "Semantic":
            results = search_engine.search(query, top_k=top_k)
        else:
            results = search_engine.search_by_keyword(query)
            # Convert to similar format
            results = [{
                'content': 'Keyword match',
                'filename': r['filename'],
                'folder': r['folder'],
                'category': r['category'],
                'similarity': 1.0
            } for r in results]
    
    if not results:
        st.info("No results found. Try a different query.")
    else:
        st.subheader(f"📚 Found {len(results)} results")
        
        for i, result in enumerate(results):
            with st.expander(f"📄 {i+1}. {result['filename']} - {result.get('similarity', 'N/A'):.3f}"):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**📁 Folder:** `{result['folder']}`")
                    st.markdown(f"**🏷️ Category:** {result.get('category', 'Uncategorized')}")
                    if 'similarity' in result:
                        st.markdown(f"**📊 Score:** {result['similarity']:.3f}")
                
                with col2:
                    # Optional: Add "Summarize" button
                    if st.button(f"🤖 Summarize", key=f"summarize_{i}"):
                        # This is where LLM would go
                        st.info("🔮 AI Summary feature coming soon!")
                
                st.markdown("**📝 Preview:**")
                preview = result.get('content', '')[:500]
                st.text(preview + ("..." if len(result.get('content', '')) > 500 else ""))

st.divider()
st.caption("🔍 Search your personal knowledge base • 💡 Try: 'neural networks', 'logistic regression'")