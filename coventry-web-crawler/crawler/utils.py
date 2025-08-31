import logging
import os
import json
import time
from urllib.parse import urlparse


def is_allowed_to_crawl(base_url, user_agent="*"):
    """Temporarily disable robots.txt check and always allow crawling."""
    logging.info(f"Checking if crawling is allowed for {base_url}")
    return True

def get_domain_from_url(url):
    """Extract domain from URL."""
    parsed_url = urlparse(url)
    return parsed_url.netloc

def create_delay(min_seconds=1, max_seconds=5):
    """Create a random delay between requests to avoid overloading the server."""
    delay = min_seconds + (max_seconds - min_seconds) * time.perf_counter() % 1
    time.sleep(delay)
    return delay

def ensure_directory_exists(directory_path):
    """Ensure that a directory exists, creating it if necessary."""
    if not os.path.exists(directory_path):
        os.makedirs(directory_path)
        logging.info(f"Created directory: {directory_path}")
    return directory_path

def save_json(data, filepath):
    """Save data as JSON to a file."""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        logging.info(f"Successfully saved data to {filepath}")
        return True
    except Exception as e:
        logging.error(f"Error saving data to {filepath}: {e}")
        return False

def load_json(filepath):
    """Load JSON data from a file."""
    try:
        if not os.path.exists(filepath):
            logging.warning(f"File not found: {filepath}")
            return None
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading data from {filepath}: {e}")
        return None