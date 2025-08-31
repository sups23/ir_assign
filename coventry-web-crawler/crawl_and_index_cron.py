#!/usr/bin/env python3
"""
Cron script to run the crawler and update the inverted index on a scheduled basis.
This script can be added to crontab to run weekly.

Example crontab entry to run every Sunday at 2 AM:
0 2 * * 0 /usr/bin/python3 /home/sups/ir_assn/coventry-web-crawler/crawl_and_index_cron.py
"""

import os
import sys
import time
import logging
import argparse
from datetime import datetime
from pathlib import Path

# Add the project directory to the path so we can import modules
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

# Set up logging
log_dir = project_dir / "logs"
os.makedirs(log_dir, exist_ok=True)

log_file = log_dir / f"crawler_cron_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

def main():
    parser = argparse.ArgumentParser(description='Run crawler and update indexes as a cron job')
    parser.add_argument('--pages', type=int, default=10, 
                        help='Number of pages to crawl (default: 10)')
    parser.add_argument('--url', type=str, 
                        default="https://pureportal.coventry.ac.uk/en/organisations/fbl-school-of-economics-finance-and-accounting/publications/",
                        help='Base URL to crawl')
    args = parser.parse_args()
    
    start_time = time.time()
    logging.info(f"Starting scheduled crawler run at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Step 1: Run the crawler
        logging.info(f"Starting crawler for URL: {args.url}, max pages: {args.pages}")
        from crawler.scraper import Scraper
        
        scraper = Scraper(args.url)
        publications_count = scraper.run(max_pages=args.pages)
        
        logging.info(f"Crawler finished, publications processed: {publications_count}")
        
        # Step 2: Update the inverted index
        logging.info("Building/updating inverted index...")
        from crawler.index_builder import build_index
        
        index_path = project_dir / "index" / "inverted_index.pkl"
        index = build_index(output_file=str(index_path))
        
        logging.info(f"Index updated successfully with {index.doc_count} documents and {len(index.index)} terms")
        
        # Create a backup of the index
        backup_dir = project_dir / "index" / "backups"
        os.makedirs(backup_dir, exist_ok=True)
        
        backup_file = backup_dir / f"inverted_index_backup_{datetime.now().strftime('%Y%m%d')}.pkl"
        import shutil
        shutil.copy2(index_path, backup_file)
        logging.info(f"Created index backup at {backup_file}")
        
        # Clean up old backups (keep only the last 5)
        backups = sorted(list(backup_dir.glob("inverted_index_backup_*.pkl")))
        if len(backups) > 5:
            for old_backup in backups[:-5]:
                os.remove(old_backup)
                logging.info(f"Removed old backup: {old_backup}")
        
        # Log completion time
        elapsed_time = time.time() - start_time
        logging.info(f"Cron job completed successfully in {elapsed_time:.2f} seconds")
        
    except Exception as e:
        logging.error(f"Error during cron job execution: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
