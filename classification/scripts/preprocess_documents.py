#!/usr/bin/env python3
import os
import json
import re
import string
import nltk
import logging
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/sups/ir_assn/classification/processor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Download NLTK resources explicitly first to ensure they're available
logger.info("Downloading NLTK resources...")
nltk.download('punkt')
nltk.download('stopwords')
nltk.download('wordnet')

# Paths
BASE_DIR = "/home/sups/ir_assn/classification"
RAW_DATA_DIR = os.path.join(BASE_DIR, "data")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")

# Ensure processed directories exist
for category in ["politics", "business", "health"]:
    os.makedirs(os.path.join(PROCESSED_DIR, category), exist_ok=True)

def preprocess_text(text):
    """
    Preprocess text by:
    1. Converting to lowercase
    2. Removing punctuation and numbers
    3. Removing stopwords
    4. Lemmatizing words
    """
    if not text:
        return ""
        
    # Convert to lowercase
    text = text.lower()
    
    # Remove punctuation and numbers
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\d+', '', text)
    
    try:
        # Tokenize with a fallback in case NLTK tokenization fails
        try:
            tokens = word_tokenize(text)
        except:
            # Simple fallback tokenization if NLTK tokenization fails
            tokens = text.split()
            
        # Remove stopwords
        try:
            stop_words = set(stopwords.words('english'))
            tokens = [token for token in tokens if token not in stop_words]
        except:
            # Proceed without stopword removal if it fails
            logger.warning("Stopword removal failed, proceeding without it")
            
        # Lemmatize
        try:
            lemmatizer = WordNetLemmatizer()
            tokens = [lemmatizer.lemmatize(token) for token in tokens]
        except:
            # Proceed without lemmatization if it fails
            logger.warning("Lemmatization failed, proceeding without it")
            
        # Join back into text
        processed_text = ' '.join(tokens)
        
        return processed_text
    except Exception as e:
        logger.error(f"Error during text preprocessing: {str(e)}")
        # Return original text with basic cleanup as fallback
        return ' '.join(text.split())

def process_documents():
    """Process all documents in the data directory"""
    logger.info("Starting document processing")
    
    categories = ["politics", "business", "health"]
    doc_count = 0
    
    for category in categories:
        category_dir = os.path.join(RAW_DATA_DIR, category)
        processed_category_dir = os.path.join(PROCESSED_DIR, category)
        
        if not os.path.exists(category_dir):
            logger.warning(f"Category directory not found: {category_dir}")
            continue
        
        logger.info(f"Processing {category} documents")
        
        for filename in os.listdir(category_dir):
            if not filename.endswith(".json"):
                continue
            
            input_path = os.path.join(category_dir, filename)
            output_path = os.path.join(processed_category_dir, filename)
            
            try:
                with open(input_path, 'r', encoding='utf-8') as f:
                    article = json.load(f)
                
                # Process content
                content = article.get('content', '')
                if content:
                    processed_content = preprocess_text(content)
                    
                    # Update article
                    article['processed_content'] = processed_content
                    
                    # Save processed article
                    with open(output_path, 'w', encoding='utf-8') as f:
                        json.dump(article, f, ensure_ascii=False, indent=2)
                    
                    doc_count += 1
                    
                    if doc_count % 10 == 0:
                        logger.info(f"Processed {doc_count} documents")
                else:
                    logger.warning(f"No content found in {input_path}, skipping")
            
            except Exception as e:
                logger.error(f"Error processing {input_path}: {str(e)}")
    
    logger.info(f"Document processing completed. Total processed: {doc_count}")
    
    return doc_count

if __name__ == "__main__":
    process_documents()