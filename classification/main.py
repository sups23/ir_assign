#!/usr/bin/env python3
import os
import sys
import time
import argparse
import subprocess
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/sups/ir_assn/classification/main.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = "/home/sups/ir_assn/classification"
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")

def check_dependencies():
    """Check if required Python packages are installed"""
    required_packages = [
        "feedparser", "requests", "beautifulsoup4", "nltk", 
        "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn"
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print("Missing required packages. Installing...")
        subprocess.call([sys.executable, "-m", "pip", "install"] + missing)
        print("Dependencies installed successfully.")
    
    return True

def run_script(script_name, description):
    """Run a Python script and handle errors"""
    script_path = os.path.join(SCRIPTS_DIR, script_name)
    
    print(f"\n{'-'*60}")
    print(f"STEP: {description}")
    print(f"{'-'*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        if result.returncode == 0:
            print(f"✓ Success: {description}")
            return True
        else:
            print(f"✗ Error: {description} failed")
            print(f"Error details: {result.stderr}")
            return False
    
    except Exception as e:
        print(f"✗ Error: Failed to run {script_name}")
        print(f"Error details: {str(e)}")
        return False

def main():
    """Main function to orchestrate the document classification pipeline"""
    parser = argparse.ArgumentParser(description='Document Classification System')
    parser.add_argument('--skip-crawl', action='store_true', help='Skip crawling step')
    parser.add_argument('--skip-preprocess', action='store_true', help='Skip preprocessing step')
    parser.add_argument('--skip-train', action='store_true', help='Skip training step')
    parser.add_argument('--classify-only', action='store_true', help='Run only the classification interface')
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print(f"DOCUMENT CLASSIFICATION SYSTEM")
    print("="*70)
    print("This script will guide you through the entire document classification process:")
    print("1. Crawling RSS feeds to collect documents (Politics, Business, Health)")
    print("2. Preprocessing the documents")
    print("3. Training classification models")
    print("4. Interactive document classification")
    print("="*70 + "\n")
    
    # Check dependencies
    print("Checking dependencies...")
    if not check_dependencies():
        return
    
    # Skip to classification if requested
    if args.classify_only:
        run_script("classify_document.py", "Running classification interface")
        return
    
    # 1. Crawl RSS feeds
    if not args.skip_crawl:
        print("\nStep 1: Crawling RSS feeds")
        print("This step will collect documents from various news sources.")
        print("This may take several minutes depending on the number of feeds.")
        
        proceed = input("Continue with crawling? (y/n): ").lower() == 'y'
        if proceed:
            run_script("rss_crawler.py", "Crawling RSS feeds")
        else:
            print("Skipping crawling step.")
    else:
        print("Skipping crawling step (--skip-crawl flag).")
    
    # 2. Preprocess documents
    if not args.skip_preprocess:
        print("\nStep 2: Preprocessing documents")
        print("This step will clean and prepare the documents for classification.")
        
        proceed = input("Continue with preprocessing? (y/n): ").lower() == 'y'
        if proceed:
            run_script("preprocess_documents.py", "Preprocessing documents")
        else:
            print("Skipping preprocessing step.")
    else:
        print("Skipping preprocessing step (--skip-preprocess flag).")
    
    # 3. Train models
    if not args.skip_train:
        print("\nStep 3: Training classification models")
        print("This step will train multiple classification models and evaluate their performance.")
        
        proceed = input("Continue with training? (y/n): ").lower() == 'y'
        if proceed:
            run_script("train_model.py", "Training classification models")
        else:
            print("Skipping training step.")
    else:
        print("Skipping training step (--skip-train flag).")
    
    # 4. Classification interface
    print("\nStep 4: Interactive document classification")
    print("This step allows you to classify new documents using the trained model.")
    
    proceed = input("Launch the classification interface? (y/n): ").lower() == 'y'
    if proceed:
        run_script("classify_document.py", "Running classification interface")
    else:
        print("Skipping classification interface.")
    
    print("\n" + "="*70)
    print("Document Classification System pipeline completed.")
    print("="*70)

if __name__ == "__main__":
    main()