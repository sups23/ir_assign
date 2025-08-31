#!/usr/bin/env python3
import os
import sys
import pickle
import nltk
import logging
import re
from sklearn.feature_extraction.text import TfidfVectorizer

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/sups/ir_assn/classification/classifier.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Make sure NLTK resources are available
nltk.download('punkt', quiet=True)
nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)

# Import stopwords and lemmatizer here to avoid import issues
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Paths
BASE_DIR = "/home/sups/ir_assn/classification"
MODELS_DIR = os.path.join(BASE_DIR, "models")
BEST_MODEL_PATH = os.path.join(MODELS_DIR, "best_model.pkl")

# Define the preprocess_text function here to avoid import issues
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

class DocumentClassifier:
    def __init__(self, model_path=BEST_MODEL_PATH):
        """Initialize the document classifier"""
        try:
            # Load the model
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model_name = model_data['name']
            self.model = model_data['model']
            self.vectorizer = model_data['vectorizer']
            
            logger.info(f"Loaded {self.model_name} classifier")
        
        except FileNotFoundError:
            logger.error(f"Model file not found: {model_path}")
            print(f"Error: Model file not found. Please train the model first.")
            sys.exit(1)
        
        except Exception as e:
            logger.error(f"Error loading model: {str(e)}")
            print(f"Error loading model: {str(e)}")
            sys.exit(1)
    
    def classify(self, text, show_preprocessing=False):
        """Classify a document"""
        try:
            # Preprocess the text
            processed_text = preprocess_text(text)
            
            if show_preprocessing:
                print("\nPreprocessed text:")
                print(processed_text)
                print("\n" + "-"*50 + "\n")
            
            # Vectorize the text
            text_vector = self.vectorizer.transform([processed_text])
            
            # Predict the category
            prediction = self.model.predict(text_vector)[0]
            
            # Get prediction probabilities if available
            probabilities = None
            if hasattr(self.model, 'predict_proba'):
                probabilities = self.model.predict_proba(text_vector)[0]
                classes = self.model.classes_
            
            return {
                'category': prediction,
                'probabilities': dict(zip(classes, probabilities)) if probabilities is not None else None
            }
        
        except Exception as e:
            logger.error(f"Error classifying text: {str(e)}")
            return {'category': 'Error', 'error': str(e)}

def main():
    """Main function to run the classifier interactively"""
    # Check if model exists
    if not os.path.exists(BEST_MODEL_PATH):
        print("Error: Model not found. Please train the model first.")
        print("Run: python scripts/train_model.py")
        return
    
    # Initialize the classifier
    classifier = DocumentClassifier()
    
    print("\n" + "="*60)
    print(f"Document Classification System")
    print("="*60)
    print(f"Using model: {classifier.model_name}")
    print("Categories: Politics, Business, Health")
    print("\nEnter text to classify. Type 'quit' to exit.")
    print("="*60 + "\n")
    
    while True:
        # Get user input
        text = input("\nEnter text to classify (or 'quit' to exit): ")
        
        if text.lower() == 'quit':
            print("\nExiting classifier. Goodbye!")
            break
        
        if not text.strip():
            print("Please enter some text to classify.")
            continue
        
        # Show preprocessing toggle
        show_preprocessing = input("Show preprocessing steps? (y/n): ").lower() == 'y'
        
        # Classify the text
        result = classifier.classify(text, show_preprocessing)
        
        # Display the result
        print("\n" + "-"*50)
        print(f"Classification result: {result['category'].upper()}")
        
        # Show probabilities if available
        if result.get('probabilities'):
            print("\nCategory probabilities:")
            for category, probability in sorted(result['probabilities'].items(), key=lambda x: x[1], reverse=True):
                print(f"  {category}: {probability:.4f} ({probability*100:.2f}%)")
        
        print("-"*50)

if __name__ == "__main__":
    main()