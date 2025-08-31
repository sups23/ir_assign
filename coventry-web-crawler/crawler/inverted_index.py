import os
import json
import logging
import re
from collections import defaultdict, Counter
import pickle
from nltk.stem import PorterStemmer
from nltk.corpus import stopwords
import nltk
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any

class InvertedIndex:
    def __init__(self, stemming=True, remove_stopwords=True):
        """
        Initialize the inverted index.
        
        Args:
            stemming: Whether to apply Porter stemming to terms
            remove_stopwords: Whether to remove common stopwords
        """
        self.index = defaultdict(lambda: defaultdict(int))  # term -> {doc_id -> frequency}
        self.documents = {}  # doc_id -> document data
        self.stemming = stemming
        self.remove_stopwords = remove_stopwords
        self.stemmer = PorterStemmer() if stemming else None
        self.doc_count = 0
        
        # Ensure NLTK resources are available
        try:
            self._download_nltk_resources()
            self.stop_words = set(stopwords.words('english')) if remove_stopwords else set()
        except Exception as e:
            logging.error(f"Error loading NLTK resources: {e}")
            self.stop_words = set()
    
    def _download_nltk_resources(self):
        """Download required NLTK resources if not already available."""
        try:
            nltk.data.find('corpora/stopwords')
        except LookupError:
            nltk.download('stopwords')
    
    def preprocess_text(self, text: str) -> List[str]:
        """
        Preprocess text by tokenizing, removing stopwords, and stemming.
        
        Args:
            text: The text to preprocess
            
        Returns:
            List of preprocessed terms
        """
        if not text:
            return []
            
        # Convert to lowercase and tokenize
        text = text.lower()
        # Remove special characters and keep alphanumeric tokens with length > 1
        tokens = [token for token in re.findall(r'\b[a-z0-9]+\b', text) if len(token) > 1]
        
        # Remove stopwords if enabled
        if self.remove_stopwords:
            tokens = [token for token in tokens if token not in self.stop_words]
            
        # Apply stemming if enabled
        if self.stemming:
            tokens = [self.stemmer.stem(token) for token in tokens]
            
        return tokens
    
    def add_document(self, doc_id: str, document: Dict[str, Any]):
        """
        Add a document to the index.
        
        Args:
            doc_id: Unique document identifier
            document: Document data dictionary
        """
        # Store the original document
        self.documents[doc_id] = document
        
        # Extract content for indexing with field-specific weights
        field_weights = {
            'title': 5,           # Title has highest importance
            'authors': 2,         # Authors are important for searching by researcher
            'journal': 2,         # Journal name is moderately important
            'publication_type_classification': 1,  # Publication type has standard weight
            'concepts': 4,        # Concepts/keywords have high importance
            'abstract': 3,        # Abstract has good relevance
            'year': 1             # Year has standard weight
        }
        
        # Dictionary to store terms with their field-weighted frequencies
        weighted_terms = defaultdict(int)
        
        # Process each field with its weight
        for field, weight in field_weights.items():
            if field == 'concepts' and document.get(field):
                # Handle concepts as a list
                concepts = document.get(field)
                if isinstance(concepts, str):
                    try:
                        concepts = json.loads(concepts)
                    except:
                        concepts = []
                
                for concept in concepts:
                    for term in self.preprocess_text(concept):
                        weighted_terms[term] += weight
            elif document.get(field):
                # Process regular text fields
                for term in self.preprocess_text(str(document.get(field))):
                    weighted_terms[term] += weight
        
        # Add to the inverted index
        for term, weight in weighted_terms.items():
            self.index[term][doc_id] = weight
            
        self.doc_count += 1
    
    def build_from_database(self, db_conn):
        """
        Build the inverted index from database records.
        
        Args:
            db_conn: Database connection object
        """
        cursor = db_conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM publications")
        
        for doc in cursor:
            # Convert concepts from JSON string to list if needed
            if isinstance(doc.get('concepts'), str):
                try:
                    doc['concepts'] = json.loads(doc['concepts'])
                except:
                    doc['concepts'] = []
                    
            # Use publication URL as document ID
            doc_id = str(doc['id'])
            self.add_document(doc_id, doc)
            
        cursor.close()
        logging.info(f"Built inverted index with {self.doc_count} documents and {len(self.index)} unique terms")
    
    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        """
        Search for documents matching the query.
        
        Args:
            query: The search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of matching documents with their scores
        """
        # Preprocess the query
        query_terms = self.preprocess_text(query)
        if not query_terms:
            return []
            
        # Document scores
        scores = defaultdict(float)
        
        # Simple TF-IDF scoring
        for term in query_terms:
            if term in self.index:
                # Calculate IDF component (log of total docs / docs with term)
                matching_docs = len(self.index[term])
                idf = 1.0
                if matching_docs > 0 and self.doc_count > 0:
                    idf = (1.0 + self.doc_count) / (1.0 + matching_docs)
                
                # For each document containing the term
                for doc_id, freq in self.index[term].items():
                    # TF-IDF score = term frequency * inverse document frequency
                    scores[doc_id] += freq * idf
        
        # Sort results by score (descending)
        results = sorted(
            [(doc_id, score) for doc_id, score in scores.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        # Return top results with document data
        top_results = []
        for doc_id, score in results[:max_results]:
            doc_data = self.documents[doc_id].copy()
            doc_data['score'] = score
            top_results.append(doc_data)
            
        return top_results
    
    def save(self, filepath: str):
        """
        Save the inverted index to disk.
        
        Args:
            filepath: Path to save the index
        """
        # Create directory if it doesn't exist
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        # Save the index data
        with open(filepath, 'wb') as f:
            pickle.dump({
                'index': dict(self.index),  # Convert defaultdict to regular dict
                'documents': self.documents,
                'stemming': self.stemming,
                'remove_stopwords': self.remove_stopwords,
                'doc_count': self.doc_count
            }, f)
        
        logging.info(f"Saved inverted index to {filepath}")
    
    @classmethod
    def load(cls, filepath: str):
        """
        Load an inverted index from disk.
        
        Args:
            filepath: Path to the saved index
            
        Returns:
            InvertedIndex instance
        """
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
            
        # Create a new instance
        index = cls(stemming=data['stemming'], remove_stopwords=data['remove_stopwords'])
        
        # Restore the index state
        index.index = defaultdict(lambda: defaultdict(int))
        for term, postings in data['index'].items():
            for doc_id, freq in postings.items():
                index.index[term][doc_id] = freq
                
        index.documents = data['documents']
        index.doc_count = data['doc_count']
        
        logging.info(f"Loaded inverted index with {index.doc_count} documents and {len(index.index)} unique terms")
        return index
