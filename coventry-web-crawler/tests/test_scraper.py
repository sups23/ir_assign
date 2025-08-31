import unittest
import time
from crawler.scraper import Scraper

class TestScraper(unittest.TestCase):

    def setUp(self):
        self.base_url = "https://pureportal.coventry.ac.uk/en/organisations/fbl-school-of-economics-finance-and-accounting/publications/"
        self.scraper = Scraper(self.base_url)

    def test_invalid_url(self):
        url = "https://www.coventry.ac.uk/invalid-url/"
        response = self.scraper.fetch(url)
        self.assertIsNone(response)

if __name__ == '__main__':
    unittest.main()