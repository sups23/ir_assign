# Document Classification System

This is a complete document classification system that crawls RSS feeds to collect documents, preprocesses them, trains multiple classification models, and provides an interface to classify new documents into three categories: Politics, Business, and Health.

## System Requirements

- Python 3.6 or higher
- Required packages: feedparser, requests, beautifulsoup4, nltk, scikit-learn, pandas, numpy, matplotlib, seaborn
  (These will be automatically installed when running the main script)

## Project Structure

```
classification/
│
├── main.py                    # Main script to run the entire pipeline
├── data/                      # Raw collected documents
│   ├── politics/
│   ├── business/
│   └── health/
├── processed/                 # Preprocessed documents
│   ├── politics/
│   ├── business/
│   └── health/
├── models/                    # Trained classification models
│
└── scripts/
    ├── rss_crawler.py         # Script to collect documents from RSS feeds
    ├── preprocess_documents.py # Script to preprocess documents
    ├── train_model.py         # Script to train and evaluate models
    └── classify_document.py   # Interactive document classification
```

## How to Use

### Step 1: Running the Complete Pipeline

To run the entire pipeline, execute the main script:

```bash
python main.py
```

This will guide you through all steps of the document classification process:
1. Crawling RSS feeds to collect documents
2. Preprocessing the documents
3. Training classification models
4. Interactive document classification

### Step 2: Running Individual Steps

You can also run individual steps of the pipeline:

```bash
# To collect documents from RSS feeds
python scripts/rss_crawler.py

# To preprocess collected documents
python scripts/preprocess_documents.py

# To train classification models
python scripts/train_model.py

# To classify new documents
python scripts/classify_document.py
```

### Step 3: Using Command-Line Options

The main script supports several command-line options:

```bash
# Skip the crawling step
python main.py --skip-crawl

# Skip the preprocessing step
python main.py --skip-preprocess

# Skip the training step
python main.py --skip-train

# Run only the classification interface
python main.py --classify-only
```

## Classification Process

1. **Data Collection**: The system collects documents from BBC News and New York Times RSS feeds for Politics, Business, and Health categories.

2. **Preprocessing**: Documents are preprocessed by:
   - Converting to lowercase
   - Removing punctuation and numbers
   - Removing stopwords
   - Lemmatizing words

3. **Model Training**: The system trains and evaluates four classification models:
   - Naive Bayes
   - Logistic Regression
   - Linear SVM
   - Random Forest

4. **Model Evaluation**: Models are evaluated using:
   - Accuracy
   - Precision, Recall, F1-score
   - Confusion matrices

5. **Document Classification**: The best-performing model is used to classify new documents.

## Testing Your System

After training the model, test it with different inputs:
- Short and long texts
- Texts with and without stopwords
- Texts from different topics
- Challenging inputs (texts that could belong to multiple categories)

## Troubleshooting

- If you encounter any issues with crawling, check your internet connection and try again later
- Make sure you have collected enough documents (at least 100) for training
- If the classification performance is poor, try collecting more diverse documents

## Citation

When using this system for academic purposes, please cite this software and any external data sources used.