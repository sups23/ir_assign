import os
import logging
import argparse
from pathlib import Path
import mysql.connector
from .database import Database
from .inverted_index import InvertedIndex

def build_index(output_file=None, stemming=True, remove_stopwords=True):
    """
    Build an inverted index from the database.
    
    Args:
        output_file: Path to save the index
        stemming: Whether to apply Porter stemming
        remove_stopwords: Whether to remove stopwords
        
    Returns:
        The built InvertedIndex instance
    """
    # Set default output file if not provided
    if not output_file:
        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "index")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, "inverted_index.pkl")
    
    logging.info(f"Building inverted index (stemming={stemming}, remove_stopwords={remove_stopwords})")
    
    # Initialize the index
    index = InvertedIndex(stemming=stemming, remove_stopwords=remove_stopwords)
    
    # Connect to the database
    db = Database()
    conn = db.connect()
    
    try:
        # Build the index from database
        index.build_from_database(conn)
        
        # Save the index
        index.save(output_file)
        logging.info(f"Index saved to {output_file}")
    finally:
        # Close the database connection
        db.close()
    
    return index

def main():
    """Command line interface for building the inverted index."""
    parser = argparse.ArgumentParser(description="Build an inverted index from the publications database")
    parser.add_argument("--output", type=str, help="Path to save the index file", default=None)
    parser.add_argument("--no-stemming", action="store_true", help="Disable Porter stemming")
    parser.add_argument("--keep-stopwords", action="store_true", help="Keep common stopwords")
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    build_index(
        output_file=args.output,
        stemming=not args.no_stemming,
        remove_stopwords=not args.keep_stopwords
    )

if __name__ == "__main__":
    main()
