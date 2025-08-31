import streamlit as st
import webbrowser
import logging
import os
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

# Import our search functionality
from crawler.inverted_index import InvertedIndex
from crawler.search import load_index, search

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def open_url(url):
    """Open a URL in the default web browser."""
    webbrowser.open_new_tab(url)

def format_authors(authors):
    """Format author names for display."""
    if not authors:
        return "Unknown"
    return authors

def main():
    # Page title and configuration
    st.set_page_config(
        page_title="Coventry Publications Search",
        page_icon="📚",
        layout="wide"
    )
    
    # Header
    st.title("📚 Coventry University Publications Search")
    st.subheader("Search for research publications from Coventry University")
    
    # Sidebar for search options
    with st.sidebar:
        st.header("Search Options")
        max_results = st.slider("Maximum Results", min_value=5, max_value=100, value=20, step=5)
        
        # Check if index exists
        default_index_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index", "inverted_index.pkl")
        index_exists = os.path.exists(default_index_path)
        
        if not index_exists:
            st.warning("⚠️ Index file not found! You need to build the index first.")
            if st.button("Build Index"):
                st.info("Building index... This may take a few minutes.")
                from crawler.index_builder import build_index
                try:
                    build_index()
                    st.success("Index built successfully!")
                    index_exists = True
                except Exception as e:
                    st.error(f"Error building index: {e}")
    
    # Search box
    query = st.text_input("Enter your search query:", placeholder="e.g., artificial intelligence finance")
    
    # Handle search
    if query and index_exists:
        with st.spinner("Searching..."):
            try:
                results = search(query, max_results=max_results)
                
                # Display results
                if results:
                    st.success(f"Found {len(results)} publications matching your query")
                    
                    # Create containers for each result
                    for i, doc in enumerate(results):
                        with st.container():
                            col1, col2 = st.columns([3, 1])
                            
                            with col1:
                                # Make title a clickable link using markdown
                                title = doc.get('title', 'Untitled')
                                url = doc.get('publication_url', '')
                                
                                # Display title and make it clickable
                                if url:
                                    st.markdown(f"### [{title}]({url})")
                                else:
                                    st.markdown(f"### {title}")
                                
                                # Display authors, journal and year
                                st.markdown(f"**Authors:** {format_authors(doc.get('authors', 'Unknown'))}")
                                
                                if doc.get('journal'):
                                    st.markdown(f"**Journal:** {doc.get('journal')}")
                                
                                # Display publication type and year in one line
                                pub_type = doc.get('publication_type_classification', '')
                                year = doc.get('year', '')
                                if pub_type or year:
                                    st.markdown(f"**Type:** {pub_type} | **Year:** {year}")
                                
                                # Show concepts if available
                                concepts = doc.get('concepts', [])
                                if concepts:
                                    if isinstance(concepts, str):
                                        try:
                                            concepts = eval(concepts)
                                        except:
                                            concepts = []
                                    
                                    st.markdown("**Keywords:**")
                                    tags_html = ' '.join([f'<span style="background-color: #e6f3ff;color: #111; padding: 2px 8px; margin: 2px; border-radius: 10px; font-size: 0.8em;">{c}</span>' for c in concepts])
                                    st.markdown(f"{tags_html}", unsafe_allow_html=True)
                            
                            with col2:
                                # Show relevance score
                                st.metric("Relevance", f"{doc.get('score', 0):.2f}")
                                
                                # Add a button to open the publication URL
                                if url:
                                    if st.button("Open Link", key=f"open_{i}"):
                                        open_url(url)
                            
                            # Add a divider between results
                            st.markdown("---")
                else:
                    st.warning("No results found. Try a different search query.")
            
            except Exception as e:
                st.error(f"Error performing search: {e}")
                logging.error(f"Search error: {e}")
    
    # Footer
    st.markdown("---")
    st.markdown("#### About")
    st.markdown("""
    This application searches through Coventry University research publications using an inverted index. 
    The search engine uses TF-IDF scoring with field weighting to provide the most relevant results.
    """)

if __name__ == "__main__":
    main()
