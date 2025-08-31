import unittest
from crawler.storage import Storage

class TestStorage(unittest.TestCase):

    def setUp(self):
        self.db_config = {
            'host': 'localhost',
            'user': 'sups',
            'password': 'password',
            'database': 'coventry_web_crawler'
        }
        self.storage = Storage(storage_type='database', db_config=self.db_config)

    def test_save_and_retrieve_publication(self):
        publication_data = {
            'title': 'Sample Publication',
            'authors': 'Author One, Author Two',
            'year': '2023',
            'link': 'http://example.com/sample-publication'
        }
        self.storage.save(publication_data)
        retrieved_data = self.storage.load()

        # Adjust the test to ignore the 'id' field in the retrieved data
        retrieved_data_without_id = [
            {key: value for key, value in publication.items() if key != 'id'}
            for publication in retrieved_data
        ]

        self.assertIn(publication_data, retrieved_data_without_id)

    def test_storage_empty_on_init(self):
        self.storage.clear()
        self.assertEqual(self.storage.load(), [])

    def tearDown(self):
        self.storage.clear()

if __name__ == '__main__':
    unittest.main()