import logging
from bs4 import BeautifulSoup
import re

class Parser:
    def __init__(self):
        pass

    def parse_publication(self, html_content):
        # Logic to extract publication details from HTML content
        pass

    def extract_authors(self, soup):
        # Logic to extract authors from BeautifulSoup object
        pass

    def extract_publication_year(self, soup):
        # Logic to extract publication year from BeautifulSoup object
        pass

    def extract_title(self, soup):
        # Logic to extract title from BeautifulSoup object
        pass

    def extract_links(self, soup):
        # Logic to extract relevant links from BeautifulSoup object
        pass

def parse_publication_page(page_content):
    """Parse the publication page to extract relevant data."""
    logging.info("Starting to parse the publication page.")
    soup = BeautifulSoup(page_content, "html.parser")
    
    publications = []

    # Select all publication items
    publication_items = soup.select('.list-results li.list-result-item')
    logging.info(f"Found {len(publication_items)} publication items.")

    for item in publication_items:
        # Extract basic publication information
        title_tag = item.select_one(".title a span")
        title = title_tag.get_text(strip=True) if title_tag else None
        
        publication_url_tag = item.select_one(".title a")
        publication_url = publication_url_tag["href"] if publication_url_tag else None
        
        # Extract authors more accurately by getting the text directly from the rendering div
        authors_text = ""
        rendering_div = item.select_one(".rendering_researchoutput_portal-short")
        if rendering_div:
            # Get all text before the date span
            date_span = rendering_div.select_one("span.date")
            if date_span:
                # Concatenate all text nodes between the title and the date
                for element in title_tag.parent.parent.next_siblings:
                    if element == date_span:
                        break
                    if element.string and element.string.strip():
                        authors_text += element.string.strip()
                    
        # Clean up authors text
        authors = authors_text.strip()
        if authors.endswith(','):
            authors = authors[:-1].strip()
        
        # Extract date/year
        date_tag = item.select_one("span.date")
        date_full = date_tag.get_text(strip=True) if date_tag else None
        # Extract year from the full date
        year = None
        if date_full:
            year_match = re.search(r'\d{4}', date_full)
            if year_match:
                year = year_match.group(0)
        
        # Extract journal information
        journal_tag = item.select_one(".journal span")
        journal = journal_tag.get_text(strip=True) if journal_tag else None
        
        # Extract volume
        volume_tag = item.select_one(".volume")
        volume = volume_tag.get_text(strip=True) if volume_tag else None
        
        # Extract issue number
        issue_tag = item.select_one(".journalnumber")
        issue = issue_tag.get_text(strip=True) if issue_tag else None
        
        # Extract pages
        pages_tag = item.select_one(".pages")
        pages = pages_tag.get_text(strip=True) if pages_tag else None
        
        # Extract number of pages
        num_pages_tag = item.select_one(".numberofpages")
        num_pages = num_pages_tag.get_text(strip=True) if num_pages_tag else None
        
        # Extract publication type information
        pub_type_tag = item.select_one("p.type")
        pub_type_family = None
        pub_type_parent = None
        pub_type_classification = None
        pub_type_peer_review = None
        
        if pub_type_tag:
            # Extract publication type family (e.g., "Research output")
            type_family_tag = pub_type_tag.select_one(".type_family")
            if type_family_tag:
                pub_type_family = type_family_tag.get_text().replace(':', '').strip()
            
            # Extract publication type parent (e.g., "Contribution to journal")
            type_parent_tag = pub_type_tag.select_one(".type_classification_parent")
            if type_parent_tag:
                pub_type_parent = type_parent_tag.get_text().split('›')[0].strip()
            
            # Extract publication type classification (e.g., "Article")
            type_classification_tags = pub_type_tag.select(".type_classification")
            if type_classification_tags:
                classifications = []
                for tag in type_classification_tags:
                    text = tag.get_text().strip()
                    if '›' in text:
                        text = text.split('›')[1].strip()
                    classifications.append(text)
                
                if classifications:
                    pub_type_classification = classifications[0]
                    # Check if it's peer-reviewed
                    if len(classifications) > 1 and 'peer-review' in classifications[1]:
                        pub_type_peer_review = True
        
        # Extract concepts/keywords
        concepts = []
        concept_tags = item.select(".concept-badge-small .concept")
        for concept_tag in concept_tags:
            concepts.append(concept_tag.get_text(strip=True))
        
        # Create a comprehensive publication data dictionary
        publication_data = {
            "title": title,
            "authors": authors,
            "date": date_full,
            "year": year,
            "publication_url": publication_url,
            "journal": journal,
            "volume": volume,
            "issue": issue,
            "pages": pages,
            "number_of_pages": num_pages,
            "publication_type_family": pub_type_family,
            "publication_type_parent": pub_type_parent,
            "publication_type_classification": pub_type_classification,
            "peer_reviewed": pub_type_peer_review,
            "concepts": concepts
        }
        
        logging.info(f"Extracted publication: {publication_data}")
        publications.append(publication_data)

    logging.info(f"Completed parsing. Total publications extracted: {len(publications)}")
    return publications