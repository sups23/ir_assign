import logging
import time
import random
import json
import os
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from playwright.sync_api import Page

class Scraper:
    def __init__(self, base_url):
        self.base_url = base_url
        self.visited_urls = set()
        self.delay = 1  # Delay in seconds between requests
        # Use the specific cf_cookies.json file in the crawler directory
        self.cookies_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cf_cookies.json")
        self.session = requests.Session()
        self.cloudflare_cookies = {}
        self.cookie_is_valid = False
        self._load_cookies_to_session()

    def fetch_page(self, page: Page = None, url: str = None, force_playwright: bool = False):
        """
        Fetch a web page using either requests (fast) or Playwright (slow but bypasses protection).
        - Uses requests by default if valid cookies exist
        - Falls back to Playwright if requests fails or when force_playwright is True
        """
        if not url:
            return None

        # First try with requests if we have valid cookies and not forcing Playwright
        if self.cookie_is_valid and not force_playwright:
            try:
                logging.info(f"Attempting to fetch {url} with requests (fast method)")
                # Debug cookies that are being sent
                self._debug_cookies_for_domain(url)
                
                # Use exact headers from a successful request
                headers = {
                    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate, br, zstd',
                    'Referer': 'https://pureportal.coventry.ac.uk/',
                    'Alt-Used': 'pureportal.coventry.ac.uk',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'same-origin',
                    'Sec-Fetch-User': '?1',
                    'Priority': 'u=0, i',
                    'Pragma': 'no-cache',
                    'Cache-Control': 'no-cache'
                }
                
                response = self.session.get(url, headers=headers, timeout=30)
                
                # Enhanced content validation to detect binary/garbled content
                is_valid_content = False
                
                try:
                    # Check if response can be decoded as UTF-8
                    content = response.text
                    
                    # Check for basic HTML structure
                    if (response.status_code == 200 and 
                        "<html" in content and 
                        "</html>" in content and
                        "Just a moment..." not in content and 
                        "Please Wait..." not in content):
                        
                        # Check for garbled content with regex for unusual character patterns
                        if not re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]{5,}', content[:1000]):
                            # Check for actual expected content elements 
                            # (adjust these selectors based on your target page)
                            soup = BeautifulSoup(content, 'html.parser')
                            if (soup.title and 
                                len(soup.find_all('a')) > 5 and  # Should have some links
                                soup.find('div', class_='container')):  # Common page element
                                
                                is_valid_content = True
                                logging.info(f"Successfully fetched with requests: {url} (Content length: {len(content)})")
                        else:
                            logging.warning("Found binary/garbled content in the response")
                    else:
                        logging.warning("Response doesn't contain valid HTML structure or has Cloudflare challenge")
                
                except UnicodeDecodeError:
                    logging.warning("Unicode decode error - likely binary/garbled content")
                
                if is_valid_content:
                    return content
                else:
                    logging.warning(f"Requests fetching returned invalid content. Status: {response.status_code}")
                    # If page is provided, fall back to Playwright
                    if page:
                        logging.info("Falling back to Playwright method")
                    else:
                        # No fallback available, just return None
                        logging.error("No Playwright page provided for fallback")
                        return None
            except Exception as e:
                logging.error(f"Error with requests fetching {url}: {e}")
                if page:
                    logging.info("Falling back to Playwright method")
                else:
                    return None
        elif not page:
            # If we don't have valid cookies and no page was provided
            logging.error("No Playwright page provided and no valid cookies for requests")
            return None
        
        # If we get here and have a page object, use Playwright
        return self._fetch_with_playwright(page, url)
    
    def _fetch_with_playwright(self, page: Page, url: str):
        """Fetch a web page using Playwright with enhanced techniques to bypass Cloudflare."""
        try:
            # Set browser fingerprint to appear more human-like
            page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Referer': 'https://pureportal.coventry.ac.uk/',
                'Origin': 'https://pureportal.coventry.ac.uk'
            })

            # Add a slight delay before navigation to mimic human behavior
            time.sleep(random.uniform(1, 3))
            
            # Navigate to the URL with timeout and wait until network is idle
            logging.info(f"Navigating to {url} with Playwright")
            
            # Try a more direct and undetected approach
            try:
                # Use a more permissive navigation approach
                page.goto(url, timeout=90000, wait_until='domcontentloaded')
                
                # Wait longer for initial page load
                time.sleep(5)
                
                # If Cloudflare is detected, handle it with a loop to catch repeated challenges
                max_challenge_attempts = 3
                challenge_attempt = 0
                
                while challenge_attempt < max_challenge_attempts:
                    # Check if we need to solve a challenge
                    if "Just a moment" in page.title() or "Cloudflare" in page.content():
                        challenge_attempt += 1
                        logging.info(f"Detected Cloudflare challenge (attempt {challenge_attempt}/{max_challenge_attempts})")
                        
                        # Take a screenshot for debugging
                        screenshot_path = os.path.join(os.path.dirname(self.cookies_file), f"cloudflare_attempt_{challenge_attempt}.png")
                        page.screenshot(path=screenshot_path)
                        
                        # Notify the user that manual intervention is needed
                        print("\n" + "="*80)
                        print(f"CLOUDFLARE CHALLENGE DETECTED (ATTEMPT {challenge_attempt}/{max_challenge_attempts})")
                        print("Please complete the verification in the browser window.")
                        print("Even if you've done this before, Cloudflare may require multiple verifications.")
                        print("DO NOT CLOSE THE BROWSER - the script will continue after verification.")
                        print("Tips for handling recurring Cloudflare challenges:")
                        print("1. Complete the verification slowly and deliberately")
                        print("2. After verification, wait at least 10-15 seconds before the page redirects")
                        print("3. If it keeps showing the challenge, try a different browser")
                        print("="*80 + "\n")
                        
                        # Wait for URL to change or title to change, indicating successful verification
                        original_url = page.url
                        original_title = page.title()
                        
                        # Wait for a longer time to allow for manual intervention
                        waited_time = 0
                        max_wait = 300  # 5 minutes max wait
                        check_interval = 5
                        
                        # Use a combination of signals to detect when the challenge is completed
                        verification_complete = False
                        while waited_time < max_wait and not verification_complete:
                            # Check if URL changed (often happens after verification)
                            if page.url != original_url:
                                logging.info(f"URL changed from {original_url} to {page.url} - challenge likely completed")
                                verification_complete = True
                                break
                                
                            # Check if title changed (no longer shows Cloudflare challenge)
                            if page.title() != original_title and "Just a moment" not in page.title():
                                logging.info(f"Page title changed - challenge likely completed")
                                verification_complete = True
                                break
                                
                            # Check if common challenge elements are gone
                            if not any(indicator in page.content() for indicator in [
                                "Just a moment...", 
                                "Checking your browser",
                                "I'm not a robot",
                                "hCaptcha",
                                "captcha-bypass"
                            ]):
                                logging.info("Challenge elements no longer detected - verification likely completed")
                                verification_complete = True
                                break
                            
                            # If still on challenge, wait and check again
                            time.sleep(check_interval)
                            waited_time += check_interval
                            
                            if waited_time % 30 == 0:  # Every 30 seconds
                                logging.info(f"Still waiting for manual verification... ({waited_time}s/{max_wait}s)")
                                print(f"Still waiting for verification to complete... ({waited_time}s/{max_wait}s)")
                        
                        # After waiting, if verification was successful, try to load the page again
                        if verification_complete:
                            logging.info("Verification appears complete, attempting to save cookies and reload page")
                            self._save_cookies(page)
                            
                            # Wait a moment before trying to navigate again
                            time.sleep(5)
                            
                            # Try to reload the page to see if we get past Cloudflare this time
                            page.reload(timeout=60000, wait_until='domcontentloaded')
                            time.sleep(10)  # Give it time to load and process
                            
                            # Continue to the next iteration to check if we're still facing a challenge
                        else:
                            # If we couldn't verify, we'll break and try to work with what we have
                            logging.warning(f"Verification did not complete after {max_wait} seconds")
                            break
                    else:
                        # No challenge detected, we're good to proceed
                        logging.info("No Cloudflare challenge detected or already bypassed")
                        break
                
                # After all attempts, try to ensure the page is fully loaded
                try:
                    page.wait_for_load_state('networkidle', timeout=30000)
                except Exception as e:
                    logging.warning(f"Timeout waiting for network idle: {e}")
                
            except Exception as e:
                logging.error(f"Error during enhanced navigation: {e}")
                return None
            
            # Get the final page content regardless of challenge outcome
            page_content = page.content()
            
            # Verify content validity
            if len(page_content) < 1000 or "Just a moment" in page_content:
                logging.warning("Retrieved content appears invalid or still showing challenge")
                return None
                
            logging.info(f"Successfully fetched with Playwright: {url} (Content length: {len(page_content)})")
            return page_content
            
        except Exception as e:
            logging.error(f"Error fetching with Playwright {url}: {e}")
            return None

    def _handle_cloudflare_challenge(self, page):
        """Enhanced method to handle various Cloudflare challenge types."""
        try:
            logging.info("Attempting to handle Cloudflare challenge...")
            
            # Wait for the page to fully load
            time.sleep(5)
            
            # Check for different types of challenge pages and apply specific strategies
            page_content = page.content()
            
            # Try clicking on common Cloudflare challenge elements with more precise selectors
            selectors_to_try = [
                # Common checkbox selectors
                "#cf-hcaptcha-container iframe",  # hCaptcha iframe
                ".hcaptcha-box",
                "iframe[src*='hcaptcha']",
                "iframe[src*='captcha']",
                "iframe[title*='challenge']",
                "#challenge-form",
                "#challenge-stage",
                "[name='h-captcha-response']",
                # Direct verification buttons
                "input[type='submit']",
                "button[type='submit']",
                "button.big-button",
                "[data-alt-text='Verify you are human']",
                "[data-testid='challenge-stage']"
            ]
            
            # First check for and handle iframes which often contain the captcha
            iframes_handled = False
            try:
                frames = page.frames
                for frame in frames:
                    try:
                        # Only process frames that look like captcha frames
                        frame_url = frame.url
                        if "captcha" in frame_url or "challenge" in frame_url or "hcaptcha" in frame_url:
                            logging.info(f"Processing captcha iframe: {frame_url}")
                            
                            # Try to find and click the checkbox in the frame
                            try:
                                if frame.query_selector(".checkbox"):
                                    logging.info("Found checkbox in frame - clicking it")
                                    # Move mouse to random position first
                                    page.mouse.move(random.randint(100, 300), random.randint(100, 300))
                                    time.sleep(1)
                                    frame.click(".checkbox")
                                    iframes_handled = True
                                    time.sleep(5)  # Wait for response after clicking
                            except Exception as e:
                                logging.warning(f"Error clicking checkbox in frame: {e}")
                    except Exception as frame_err:
                        logging.warning(f"Error processing frame: {frame_err}")
            except Exception as frames_err:
                logging.warning(f"Error processing frames: {frames_err}")
            
            # If iframes were handled, give some time for the page to update
            if iframes_handled:
                logging.info("Handled captcha in iframe, waiting for page response...")
                time.sleep(10)
                return
            
            # If no iframes were handled, try clicking on the main page elements
            for selector in selectors_to_try:
                try:
                    element = page.query_selector(selector)
                    if element:
                        logging.info(f"Found element with selector: {selector}")
                        
                        # Take different actions based on element type
                        if "iframe" in selector:
                            # For iframes, we need to click in the right spot
                            iframe_box = element.bounding_box()
                            if iframe_box:
                                # Click in the middle of the iframe
                                page.mouse.click(
                                    iframe_box["x"] + iframe_box["width"] / 2,
                                    iframe_box["y"] + iframe_box["height"] / 2
                                )
                                logging.info(f"Clicked in the middle of iframe {selector}")
                                time.sleep(5)
                        else:
                            # For regular elements, just click them
                            element.scroll_into_view_if_needed()
                            time.sleep(1)
                            page.mouse.move(
                                random.randint(100, 300), 
                                random.randint(100, 300)
                            )
                            time.sleep(1)
                            element.click(force=True)
                            logging.info(f"Clicked on element {selector}")
                            time.sleep(5)
                except Exception as e:
                    logging.warning(f"Error interacting with {selector}: {e}")
            
            # Perform additional human-like interactions to help bypass detection
            self._simulate_human_behavior(page)
            
            # Final wait to let any challenge processing complete
            time.sleep(10)
            logging.info("Completed Cloudflare challenge handling attempts")
            
        except Exception as e:
            logging.warning(f"Error handling Cloudflare challenge: {e}")

    def _simulate_human_behavior(self, page):
        """Simulate more extensive human-like behavior to help bypass Cloudflare."""
        try:
            logging.info("Simulating human-like behavior to bypass Cloudflare...")
            
            # Move mouse to random position
            page.mouse.move(random.randint(100, 300), random.randint(100, 300))
            time.sleep(random.uniform(0.5, 1))
            
            # Scroll down slowly
            for i in range(3):
                page.mouse.wheel(0, random.randint(100, 200))
                time.sleep(random.uniform(0.8, 1.2))
            
            # Move mouse again
            page.mouse.move(random.randint(200, 500), random.randint(200, 400))
            time.sleep(random.uniform(0.5, 1))
            
            # Try to find and click any buttons that might be part of the challenge
            try:
                button_selectors = [
                    "button:visible", 
                    "input[type='submit']:visible", 
                    ".ray-id", 
                    "#challenge-running",
                    "a.button",
                    "#challenge-form"
                ]
                
                for selector in button_selectors:
                    element = page.query_selector(selector)
                    if element:
                        logging.info(f"Found and clicking element with selector: {selector}")
                        page.click(selector)
                        time.sleep(random.uniform(1, 2))
                        break
            except Exception as e:
                logging.warning(f"Error clicking elements: {e}")
            
            # Type something random (simulates user activity)
            try:
                page.keyboard.press("Tab")
                time.sleep(random.uniform(0.3, 0.7))
                page.keyboard.press("Tab")
                time.sleep(random.uniform(0.3, 0.7))
            except:
                pass
            
            # Final scroll
            page.mouse.wheel(0, random.randint(200, 400))
            time.sleep(random.uniform(1, 2))
            
            logging.info("Completed human behavior simulation")
            
        except Exception as e:
            logging.warning(f"Error simulating human behavior: {e}")

    def _save_cookies(self, page):
        """Save Cloudflare cookies from Playwright for future use with both Playwright and requests."""
        try:
            # Extract all cookies from the browser context
            cookies = page.context.cookies()
            
            # Check if we have the Cloudflare cookies we need
            cf_cookies = [cookie for cookie in cookies if cookie['name'] in ['cf_clearance', 'cf_bm']]
            
            # Log all cookie names for debugging
            all_cookie_names = [cookie['name'] for cookie in cookies]
            logging.info(f"All cookies found in browser: {all_cookie_names}")
            
            if cf_cookies:
                # Log cookie details for debugging
                for cookie in cf_cookies:
                    logging.info(f"Found Cloudflare cookie: {cookie['name']} with value {cookie['value'][:5]}... for domain {cookie['domain']}")
                
                # Save all cookies for Playwright - force writing to the file
                cookies_path = os.path.abspath(self.cookies_file)
                
                # Ensure the directory exists and file is writable
                try:
                    # Force create/touch the file if it doesn't exist
                    if not os.path.exists(cookies_path):
                        with open(cookies_path, 'w') as f:
                            f.write('[]')
                        logging.info(f"Created empty cookie file at {cookies_path}")
                        
                    # Ensure it's writable
                    if not os.access(cookies_path, os.W_OK):
                        logging.warning(f"File {cookies_path} is not writable, attempting to change permissions")
                        os.chmod(cookies_path, 0o666)  # Make file writable by all
                except Exception as e:
                    logging.warning(f"Error preparing cookie file: {e}")
                
                # Write the cookies to the file
                try:
                    with open(cookies_path, 'w') as f:
                        json.dump(cookies, f, indent=2)
                    logging.info(f"Successfully saved {len(cookies)} cookies to {cookies_path}")
                    
                    # Verify file was written correctly
                    if os.path.getsize(cookies_path) > 0:
                        logging.info(f"Verified that cookie file {cookies_path} has content")
                    else:
                        logging.warning(f"Cookie file {cookies_path} appears to be empty after writing")
                except Exception as e:
                    logging.error(f"Failed to write cookies to {cookies_path}: {e}")
                
                # Also update the requests session with these cookies
                for cookie in cf_cookies:
                    self.session.cookies.set(
                        cookie['name'], 
                        cookie['value'], 
                        domain=cookie['domain'],
                        path=cookie.get('path', '/'),
                        secure=cookie.get('secure', True),
                        rest={'HttpOnly': cookie.get('httpOnly', True)}
                    )
                    # Also store in our dictionary
                    self.cloudflare_cookies[cookie['name']] = cookie['value']
                
                logging.info("Updated requests session with Cloudflare cookies")
                self.cookie_is_valid = True
                
                # Return True to indicate success
                return True
            else:
                logging.warning("No Cloudflare cookies found to save - this likely means the challenge wasn't completed")
                return False
        except Exception as e:
            logging.warning(f"Error saving cookies: {e}")
            self.cookie_is_valid = False
            return False

    def _load_cookies(self, page):
        """Load previously saved Cloudflare cookies into Playwright."""
        try:
            if os.path.exists(self.cookies_file):
                with open(self.cookies_file, 'r') as f:
                    cookies = json.load(f)
                page.context.add_cookies(cookies)
                logging.info(f"Loaded Cloudflare cookies into Playwright from {self.cookies_file}")
        except Exception as e:
            logging.warning(f"Error loading cookies into Playwright: {e}")
    
    def _load_cookies_to_session(self):
        """Load previously saved Cloudflare cookies into requests session."""
        try:
            if os.path.exists(self.cookies_file):
                with open(self.cookies_file, 'r') as f:
                    cookies = json.load(f)
                
                # Extract Cloudflare cookies
                cf_cookies = [cookie for cookie in cookies if cookie['name'] in ['cf_clearance', 'cf_bm']]
                
                if cf_cookies:
                    logging.info(f"Found {len(cf_cookies)} Cloudflare cookies in file")
                    for cookie in cf_cookies:
                        logging.info(f"Loading cookie: {cookie['name']} for domain {cookie['domain']}")
                        self.session.cookies.set(
                            cookie['name'], 
                            cookie['value'], 
                            domain=cookie['domain'],
                            path=cookie.get('path', '/'),
                            secure=cookie.get('secure', True),
                            rest={'HttpOnly': cookie.get('httpOnly', True)}
                        )
                        # Also store in our dictionary
                        self.cloudflare_cookies[cookie['name']] = cookie['value']
                    
                    logging.info(f"Loaded Cloudflare cookies into requests session from {self.cookies_file}")
                    self.cookie_is_valid = True  # Assume cookies are valid until proven otherwise
                else:
                    logging.warning("No Cloudflare cookies found in saved file")
            else:
                logging.info(f"No cookies file found at {os.path.abspath(self.cookies_file)}, will need to use Playwright first")
                self.cookie_is_valid = False
        except Exception as e:
            logging.warning(f"Error loading cookies into requests session: {e}")
            self.cookie_is_valid = False

    def _debug_cookies_for_domain(self, url):
        """Debug method to log cookies being sent for a specific domain."""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            cookies = self.session.cookies.get_dict(domain=domain)
            cf_cookies = {k: v for k, v in cookies.items() if k in ['cf_clearance', 'cf_bm']}
            if cf_cookies:
                logging.info(f"Cloudflare cookies for domain {domain}: {cf_cookies}")
            else:
                logging.warning(f"No Cloudflare cookies found for domain {domain}")
                
            # Check if cookies are being correctly set in the session
            all_cookies = requests.utils.dict_from_cookiejar(self.session.cookies)
            logging.info(f"All cookies in session: {list(all_cookies.keys())}")
        except Exception as e:
            logging.warning(f"Error debugging cookies for domain {url}: {e}")

    def crawl(self, base_url, page, delay=5, storage=None, max_pages=None):
        """
        Main crawling function to recursively crawl the website.
        
        Args:
            base_url: The base URL to start crawling from
            page: The Playwright page object
            delay: Delay between requests in seconds
            storage: Optional Storage instance for saving data
            max_pages: Maximum number of pages to crawl (None = no limit)
        
        Returns:
            Tuple of (publications_count, publications_list)
        """
        from .parser import parse_publication_page
        
        logging.info("Starting crawl process...")
        next_page = base_url
        publications_count = 0
        all_publications = []
        pages_crawled = 0

        try:
            while next_page and (max_pages is None or pages_crawled < max_pages):
                pages_crawled += 1
                logging.info(f"Crawling page {pages_crawled}" + 
                             (f" of {max_pages}" if max_pages else "") + 
                             f": {next_page}")
                
                # Skip if already visited
                if next_page in self.visited_urls:
                    logging.info(f"Skipping already visited page: {next_page}")
                    break
                
                # Mark as visited
                self.visited_urls.add(next_page)
                
                # Fetch the page content
                page_content = self.fetch_page(page, next_page)
                if not page_content:
                    logging.error(f"Failed to fetch content from {next_page}")
                    break

                # Parse publications from the page
                publications = parse_publication_page(page_content)
                publications_count += len(publications)
                all_publications.extend(publications)
                
                logging.info(f"Found {len(publications)} publications on this page. Total so far: {publications_count}")

                # Find the next page link
                soup = BeautifulSoup(page_content, "html.parser")
                next_page_tag = soup.select_one(".pages a.nextLink")
                next_page = urljoin(base_url, next_page_tag["href"]) if next_page_tag else None
                
                if next_page:
                    logging.info(f"Found next page link: {next_page}")
                else:
                    logging.info("No next page link found, crawling complete")
                
                # Check if we've reached the maximum pages limit
                if max_pages and pages_crawled >= max_pages:
                    logging.info(f"Reached maximum page limit ({max_pages}), stopping crawl")
                    break

                # Add random delay between requests
                delay_time = random.uniform(delay, delay + 5)
                logging.info(f"Waiting {delay_time:.2f} seconds before fetching next page...")
                time.sleep(delay_time)

        except Exception as e:
            logging.error(f"Error during crawling: {e}")
        
        logging.info(f"Crawling completed. Pages crawled: {pages_crawled}, publications found: {publications_count}")
        return publications_count, all_publications

    def save_publications(self, publications, storage_type=None):
        """
        Save the publications to the database using Storage.
        
        Args:
            publications: List of publication dictionaries to save
            storage_type: Optional storage type parameter
            
        Returns:
            Number of publications successfully saved
        """
        from .storage import Storage
        
        if not publications:
            logging.info("No publications to save")
            return 0
        
        # Create storage instance - Storage class doesn't accept storage_type
        storage = Storage()
        try:
            saved_count = storage.save_publications(publications)
            logging.info(f"Saved {saved_count} out of {len(publications)} publications to database")
            return saved_count
        except Exception as e:
            logging.error(f"Error saving publications to database: {e}")
            return 0
        finally:
            storage.close()

    def respect_robots_txt(self):
        # Implement logic to respect robots.txt
        pass

    def run(self, max_pages=None):
        """
        Start the crawling process using Playwright with Firefox browser.
        
        Args:
            max_pages: Maximum number of pages to crawl (None = no limit)
        """
        from playwright.sync_api import sync_playwright
        
        logging.info(f"Starting crawler run for {self.base_url}" + 
                     (f" (max {max_pages} pages)" if max_pages else ""))
        
        # Create directory for browser user data if it doesn't exist
        user_data_dir = os.path.join(os.path.dirname(self.cookies_file), "browser_data")
        os.makedirs(user_data_dir, exist_ok=True)
        
        with sync_playwright() as p:
            browser = p.firefox.launch(
                headless=False
            )

            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0',
                locale='en-US',
                timezone_id='America/New_York',
                color_scheme='light',
                accept_downloads=True
            )

            page = context.new_page()
            page.set_extra_http_headers({
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            })
            
            # Load the existing cookies from cf_cookies.json
            self._load_cookies(page)
            
            # Mark cookies as valid since we have them in the file
            self.cookie_is_valid = True
            
            # Log the cookies being used
            logging.info("Using existing Cloudflare cookies from cf_cookies.json")
            
            try:
                # Start the crawling process to collect publications with page limit
                count, publications = self.crawl(self.base_url, page, delay=3, max_pages=max_pages)
                
                # Save the publications to the database
                if publications:
                    saved_count = self.save_publications(publications)
                    logging.info(f"Crawling summary: Crawled {max_pages if max_pages else 'all'} pages, " +
                                 f"found {count} publications, saved {saved_count} to database")
                else:
                    logging.warning("No publications were found during crawling")
            finally:
                browser.close()
                logging.info("Browser closed, crawling run complete.")