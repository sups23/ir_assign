# Coventry University Web Crawler

This project is a web crawler designed to function as a vertical search engine for retrieving publications from Coventry University's School of Economics, Finance and Accounting. The crawler adheres to the rules specified in the `robots.txt` file of the target website and operates politely to avoid overwhelming the server.

## Project Structure

```
coventry-web-crawler
├── crawler
│   ├── __init__.py
│   ├── main.py
│   ├── scraper.py
│   ├── parser.py
│   ├── storage.py
│   └── utils.py
├── tests
│   ├── __init__.py
│   ├── test_scraper.py
│   ├── test_parser.py
│   └── test_storage.py
├── requirements.txt
├── .gitignore
├── README.md
└── LICENSE
```

## Installation

To set up the project, clone the repository and install the required dependencies:

```bash
git clone <repository-url>
cd coventry-web-crawler
pip install -r requirements.txt
```

## Usage

To run the crawler, execute the following command:

```bash
python -m crawler.main
```

This will start the crawling process, which will retrieve and store publication data from the specified website.

## Contributing

Contributions are welcome! Please feel free to submit a pull request or open an issue for any suggestions or improvements.

## License

This project is licensed under the MIT License. See the LICENSE file for more details.