import logging
import argparse
from .scraper import Scraper
from .index_builder import build_index

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main(base_url=None, max_pages=None, build_inverted_index=False):
    """
    Main entry point for the crawler.
    
    Args:
        base_url: The URL to start crawling from
        max_pages: Maximum number of pages to crawl
        build_inverted_index: Whether to build the inverted index after crawling
    """
    if not base_url:
        base_url = "https://pureportal.coventry.ac.uk/en/organisations/fbl-school-of-economics-finance-and-accounting/publications/"
    
    logging.info(f"Starting crawler for URL: {base_url}" + (f" (max {max_pages} pages)" if max_pages else ""))
    
    # Initialize and run the scraper
    scraper = Scraper(base_url)
    scraper.run(max_pages=max_pages)
    
    # Build the inverted index if requested
    if build_inverted_index:
        logging.info("Building inverted index...")
        build_index()

if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Coventry University Publications Crawler")
    parser.add_argument("--url", type=str, help="URL to start crawling from", 
                       default="https://pureportal.coventry.ac.uk/en/organisations/fbl-school-of-economics-finance-and-accounting/publications/")
    parser.add_argument("--pages", type=int, help="Maximum number of pages to crawl", default=None)
    parser.add_argument("--build-index", action="store_true", help="Build inverted index after crawling")
    
    args = parser.parse_args()
    
    main(args.url, args.pages, args.build_index)
