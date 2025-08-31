import os
import logging
import argparse
from pathlib import Path
from .inverted_index import InvertedIndex

def load_index(index_file=None):
    """
    Load the inverted index from file.
    
    Args:
        index_file: Path to the index file
        
    Returns:
        The loaded InvertedIndex instance
    """
    # Set default index file if not provided
    if not index_file:
        index_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "index")
        index_file = os.path.join(index_dir, "inverted_index.pkl")
    
    if not os.path.exists(index_file):
        raise FileNotFoundError(f"Index file not found: {index_file}")
    
    return InvertedIndex.load(index_file)

def search(query, index_file=None, max_results=10):
    """
    Search for documents matching the query.
    
    Args:
        query: Search query string
        index_file: Path to the index file
        max_results: Maximum number of results to return
        
    Returns:
        List of matching documents
    """
    # Load the index
    index = load_index(index_file)
    
    # Perform the search
    return index.search(query, max_results=max_results)

def display_results(results):
    """
    Display search results in a formatted way.
    
    Args:
        results: List of result documents
    """
    if not results:
        print("No matching documents found.")
        return
    
    print(f"\nFound {len(results)} matching documents:\n")
    
    for i, doc in enumerate(results):
        print(f"{i+1}. {doc.get('title', 'Untitled')} (Score: {doc.get('score', 0):.4f})")
        if doc.get('authors'):
            print(f"   Authors: {doc.get('authors', 'Unknown')}")
        if doc.get('year'):
            print(f"   Year: {doc.get('year', 'Unknown')}")
        if doc.get('journal'):
            print(f"   Journal: {doc.get('journal', 'Unknown')}")
        if doc.get('publication_url'):
            print(f"   URL: {doc.get('publication_url', '')}")
        print()

def main():
    """Command line interface for searching the inverted index."""
    parser = argparse.ArgumentParser(description="Search publications using the inverted index")
    parser.add_argument("query", type=str, help="Search query")
    parser.add_argument("--index", type=str, help="Path to the index file", default=None)
    parser.add_argument("--max-results", type=int, help="Maximum number of results", default=10)
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    try:
        results = search(args.query, index_file=args.index, max_results=args.max_results)
        display_results(results)
    except Exception as e:
        logging.error(f"Error during search: {e}")

if __name__ == "__main__":
    main()
