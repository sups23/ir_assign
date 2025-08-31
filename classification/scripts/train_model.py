#!/usr/bin/env python3
import os
import json
import numpy as np
import pandas as pd
import logging
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/sups/ir_assn/classification/model_training.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = "/home/sups/ir_assn/classification"
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")
MODELS_DIR = os.path.join(BASE_DIR, "models")

# Ensure models directory exists
os.makedirs(MODELS_DIR, exist_ok=True)

def load_processed_data():
    """Load processed documents into a DataFrame"""
    data = []
    categories = ["politics", "business", "health"]
    
    for category in categories:
        category_dir = os.path.join(PROCESSED_DIR, category)
        
        if not os.path.exists(category_dir):
            logger.warning(f"Category directory not found: {category_dir}")
            continue
        
        logger.info(f"Loading {category} documents")
        
        for filename in os.listdir(category_dir):
            if not filename.endswith(".json"):
                continue
            
            file_path = os.path.join(category_dir, filename)
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    article = json.load(f)
                
                data.append({
                    'title': article.get('title', ''),
                    'content': article.get('content', ''),
                    'processed_content': article.get('processed_content', ''),
                    'category': article.get('category', ''),
                    'url': article.get('url', '')
                })
            
            except Exception as e:
                logger.error(f"Error loading {file_path}: {str(e)}")
    
    df = pd.DataFrame(data)
    logger.info(f"Loaded {len(df)} documents")
    
    # Display category distribution
    category_counts = df['category'].value_counts()
    logger.info(f"Category distribution:\n{category_counts}")
    
    return df

def train_classifiers(df):
    """Train and evaluate multiple classifiers"""
    logger.info("Starting model training")
    
    # Check if we have enough data
    if len(df) < 30:
        logger.warning(f"Only {len(df)} documents available. Consider collecting more data.")
    
    # Prepare data
    X = df['processed_content']
    y = df['category']
    
    # Create train and test sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # TF-IDF Vectorization
    vectorizer = TfidfVectorizer(max_features=5000)
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)
    
    # Save the vectorizer for later use
    with open(os.path.join(MODELS_DIR, 'tfidf_vectorizer.pkl'), 'wb') as f:
        pickle.dump(vectorizer, f)
    
    # List of classifiers to train
    classifiers = {
        'Naive Bayes': MultinomialNB(),
        'Logistic Regression': LogisticRegression(max_iter=1000, C=1.0),
        'Linear SVM': LinearSVC(C=1.0, max_iter=10000),
        'Random Forest': RandomForestClassifier(n_estimators=100)
    }
    
    results = {}
    
    # Train and evaluate each classifier
    for name, classifier in classifiers.items():
        logger.info(f"Training {name} classifier")
        
        try:
            # Train the model
            classifier.fit(X_train_tfidf, y_train)
            
            # Make predictions
            y_pred = classifier.predict(X_test_tfidf)
            
            # Evaluate
            accuracy = accuracy_score(y_test, y_pred)
            report = classification_report(y_test, y_pred)
            conf_matrix = confusion_matrix(y_test, y_pred)
            
            logger.info(f"{name} accuracy: {accuracy:.4f}")
            logger.info(f"{name} classification report:\n{report}")
            
            # Save results
            results[name] = {
                'accuracy': accuracy,
                'classification_report': report,
                'confusion_matrix': conf_matrix,
                'model': classifier
            }
            
            # Save the model
            with open(os.path.join(MODELS_DIR, f'{name.lower().replace(" ", "_")}_model.pkl'), 'wb') as f:
                pickle.dump(classifier, f)
        
        except Exception as e:
            logger.error(f"Error training {name} classifier: {str(e)}")
    
    # Find the best model
    best_model = max(results.items(), key=lambda x: x[1]['accuracy'])
    logger.info(f"Best model: {best_model[0]} with accuracy {best_model[1]['accuracy']:.4f}")
    
    # Save the best model separately
    with open(os.path.join(MODELS_DIR, 'best_model.pkl'), 'wb') as f:
        pickle.dump({
            'name': best_model[0],
            'model': best_model[1]['model'],
            'vectorizer': vectorizer
        }, f)
    
    # Plot confusion matrices
    plot_confusion_matrices(results, list(y.unique()))
    
    return results

def plot_confusion_matrices(results, categories):
    """Plot and save confusion matrices for all models"""
    try:
        plt.figure(figsize=(20, 15))
        
        for i, (name, result) in enumerate(results.items(), 1):
            plt.subplot(2, 2, i)
            conf_matrix = result['confusion_matrix']
            
            sns.heatmap(
                conf_matrix, 
                annot=True, 
                fmt='d', 
                cmap='Blues',
                xticklabels=categories,
                yticklabels=categories
            )
            
            plt.title(f'Confusion Matrix: {name}')
            plt.ylabel('True Label')
            plt.xlabel('Predicted Label')
        
        plt.tight_layout()
        plt.savefig(os.path.join(MODELS_DIR, 'confusion_matrices.png'))
        logger.info(f"Saved confusion matrices to {os.path.join(MODELS_DIR, 'confusion_matrices.png')}")
    
    except Exception as e:
        logger.error(f"Error plotting confusion matrices: {str(e)}")

def main():
    """Main function to train and evaluate models"""
    # Load data
    df = load_processed_data()
    
    if len(df) < 10:
        logger.error("Not enough data to train models. Please run the crawler first.")
        return
    
    # Train models
    train_classifiers(df)
    
    logger.info("Model training completed")

if __name__ == "__main__":
    main()