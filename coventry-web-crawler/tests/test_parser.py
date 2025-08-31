import unittest
from crawler.parser import parse_publication_page

class TestParser(unittest.TestCase):

    def test_parse_publication_page(self):
        html_content = """
        <html>
            <body>
                <ul class="list-results">
                    <li class="list-result-item list-result-item-1">
                        <div class="result-container">
                            <div class="rendering rendering_researchoutput  rendering_researchoutput_portal-short rendering_contributiontojournal rendering_portal-short rendering_contributiontojournal_portal-short">
                                <h3 class="title">
                                    <a rel="ContributionToJournal" href="https://pureportal.coventry.ac.uk/en/publications/assessing-the-determinants-of-participation-in-the-circular-plast-2" class="link">
                                        <span>Assessing the determinants of participation in the circular plastic economy by Nigerian students</span>
                                    </a>
                                </h3>
                                Okoya, S. A., Oyinlola, M., Ajala, O., Kolade, O., Adefila, A. &amp; Akinlabi, E.,
                                <span class="date">2 Jan 2025</span>,
                                <span class="journal">In: <a rel="Journal" href="#" class="link" tabindex="-1">
                                    <span>International Journal of Sustainability in Higher Education.</span>
                                </a></span>
                                <span class="volume">26</span>,
                                <span class="journalnumber">1</span>,
                                <span class="pages">p. 37-62</span>
                                <span class="numberofpages">26 p.</span>
                            </div>
                        </div>
                    </li>
                </ul>
            </body>
        </html>
        """
        expected_data = [
            {
                'title': 'Assessing the determinants of participation in the circular plastic economy by Nigerian students',
                'authors': 'Okoya, S. A., Oyinlola, M., Ajala, O., Kolade, O., Adefila, A. & Akinlabi, E.,',
                'year': '2 Jan 2025',
                'publication_url': 'https://pureportal.coventry.ac.uk/en/publications/assessing-the-determinants-of-participation-in-the-circular-plast-2',
                'journal': 'International Journal of Sustainability in Higher Education.',
                'volume': '26',
                'pages': 'p. 37-62'
            }
        ]
        result = parse_publication_page(html_content)
        self.assertEqual(result, expected_data)

    def test_handle_empty_html(self):
        html_content = ""
        result = parse_publication_page(html_content)
        self.assertEqual(result, [])

    def test_handle_invalid_html(self):
        html_content = "<html><body><div></div></body></html>"
        result = parse_publication_page(html_content)
        self.assertEqual(result, [])

if __name__ == '__main__':
    unittest.main()