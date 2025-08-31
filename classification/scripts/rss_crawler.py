#!/usr/bin/env python3
import feedparser
import requests
import os
import time
import re
import json
from bs4 import BeautifulSoup
from datetime import datetime
import hashlib
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/sups/ir_assn/classification/crawler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Define RSS feed URLs for each category
RSS_FEEDS = {
    "politics": [
        "http://feeds.bbci.co.uk/news/politics/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml"
    ],
    "business": [
        "http://feeds.bbci.co.uk/news/business/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml"
    ],
    "health": [
        "http://feeds.bbci.co.uk/news/health/rss.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Health.xml"
    ]
}

# Base directory for storing data
BASE_DIR = "/home/sups/ir_assn/classification/data"

def clean_text(text):
    """Clean the text by removing HTML tags and extra whitespace"""
    # Remove HTML tags
    text = re.sub(r'<.*?>', '', text)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_content(url):
    """Extract the main content from an article"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            logger.warning(f"Failed to fetch {url}, status code: {response.status_code}")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for article content - this may need to be adjusted based on the site structure
        article_text = ""
        
        # BBC articles
        if "bbc.co.uk" in url or "bbc.com" in url:
            paragraphs = soup.select('article p')
            if not paragraphs:
                paragraphs = soup.select('.story-body__inner p')
            if not paragraphs:
                paragraphs = soup.select('[data-component="text-block"] p')
            
            article_text = ' '.join([p.get_text() for p in paragraphs])
        
        # NYT articles
        elif "nytimes.com" in url:
            paragraphs = soup.select('section[name="articleBody"] p')
            if not paragraphs:
                paragraphs = soup.select('.StoryBodyCompanionColumn p')
            
            article_text = ' '.join([p.get_text() for p in paragraphs])
        
        # Generic approach for other sites
        else:
            # Try common content containers
            content_selectors = [
                'article', '.article-content', '.content', 'main',
                '[role="main"]', '.post-content', '.entry-content'
            ]
            
            for selector in content_selectors:
                content = soup.select_one(selector)
                if content:
                    paragraphs = content.find_all('p')
                    article_text = ' '.join([p.get_text() for p in paragraphs])
                    break
            
            # If nothing found, just get all paragraphs
            if not article_text:
                paragraphs = soup.find_all('p')
                article_text = ' '.join([p.get_text() for p in paragraphs])
        
        return clean_text(article_text)
    
    except Exception as e:
        logger.error(f"Error extracting content from {url}: {str(e)}")
        return None

def parse_feed(feed_url, category):
    """Parse an RSS feed and extract articles"""
    logger.info(f"Parsing feed: {feed_url} for category: {category}")
    try:
        feed = feedparser.parse(feed_url)
        
        if not feed.entries:
            logger.warning(f"No entries found in feed: {feed_url}")
            return 0
        
        count = 0
        for entry in feed.entries:
            title = entry.get('title', '')
            link = entry.get('link', '')
            published = entry.get('published', datetime.now().strftime('%Y-%m-%d'))
            summary = entry.get('summary', '')
            
            if not link:
                continue
            
            # Generate a unique filename using hash of the URL
            filename = hashlib.md5(link.encode()).hexdigest() + '.json'
            file_path = os.path.join(BASE_DIR, category, filename)
            
            # Skip if already downloaded
            if os.path.exists(file_path):
                continue
            
            # Extract full content
            content = extract_content(link)
            
            # Use summary if content extraction failed
            if not content or len(content) < 100:
                content = clean_text(summary)
            
            # Skip if content is too short
            if not content or len(content) < 50:
                logger.warning(f"Content too short for {link}, skipping")
                continue
            
            # Save article
            article_data = {
                'title': title,
                'url': link,
                'published': published,
                'category': category,
                'content': content,
                'source': feed_url
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(article_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Saved article: {title} ({category})")
            count += 1
            
            # Be nice to the servers
            time.sleep(1)
        
        return count
    
    except Exception as e:
        logger.error(f"Error parsing feed {feed_url}: {str(e)}")
        return 0

def main():
    """Main function to crawl all feeds"""
    total_articles = 0
    
    # Ensure all category directories exist
    for category in RSS_FEEDS:
        os.makedirs(os.path.join(BASE_DIR, category), exist_ok=True)
    
    # Process each feed
    for category, feeds in RSS_FEEDS.items():
        logger.info(f"Processing {category} feeds")
        for feed_url in feeds:
            count = parse_feed(feed_url, category)
            total_articles += count
            logger.info(f"Collected {count} articles from {feed_url}")
    
    logger.info(f"Crawling completed. Total articles collected: {total_articles}")

if __name__ == "__main__":
    main()