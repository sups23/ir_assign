import mysql.connector
import os
import logging
import json
from datetime import datetime
from mysql.connector import errorcode

class Database:
    def __init__(self, config=None):
        # Default MySQL configuration
        self.config = config or {
            'user': 'sups',
            'password': 'password',
            'host': 'localhost',
            'database': 'coventry_web_crawler',
            'raise_on_warnings': True
        }
        self.conn = None
        self.create_database_if_not_exists()
        self.create_tables_if_not_exist()
    
    def connect(self):
        """Connect to the MySQL database."""
        if self.conn is None:
            try:
                self.conn = mysql.connector.connect(**self.config)
            except mysql.connector.Error as err:
                if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
                    logging.error("Something is wrong with your MySQL username or password")
                elif err.errno == errorcode.ER_BAD_DB_ERROR:
                    logging.error(f"Database {self.config['database']} does not exist")
                else:
                    logging.error(f"MySQL connection error: {err}")
                raise
        return self.conn
    
    def create_database_if_not_exists(self):
        """Create the database if it doesn't exist."""
        try:
            # Connect without specifying database
            config_without_db = self.config.copy()
            database_name = config_without_db.pop('database', None)
            
            conn = mysql.connector.connect(**config_without_db)
            cursor = conn.cursor()
            
            # Check if database exists first
            cursor.execute("SHOW DATABASES")
            databases = [db[0] for db in cursor]
            
            # Create database only if it doesn't exist
            if database_name and database_name not in databases:
                cursor.execute(f"CREATE DATABASE {database_name} DEFAULT CHARACTER SET 'utf8'")
                logging.info(f"Database {database_name} created successfully")
            else:
                logging.info(f"Database {database_name} already exists, skipping creation")
            
            cursor.close()
            conn.close()
            
        except mysql.connector.Error as err:
            logging.error(f"Error creating database: {err}")
            raise
    
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def create_tables_if_not_exist(self):
        """Create tables if they don't exist."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            
            # Check if tables already exist
            cursor.execute(f"SHOW TABLES IN {self.config['database']}")
            existing_tables = [table[0] for table in cursor]
            
            # Create a single denormalized publications table
            if 'publications' not in existing_tables:
                cursor.execute('''
                CREATE TABLE publications (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title TEXT,
                    authors TEXT,
                    date TEXT,
                    year INT,
                    publication_url VARCHAR(1024) UNIQUE,
                    journal TEXT,
                    volume TEXT,
                    issue TEXT,
                    pages TEXT,
                    number_of_pages TEXT,
                    publication_type_family TEXT,
                    publication_type_parent TEXT,
                    publication_type_classification TEXT,
                    peer_reviewed BOOLEAN,
                    concepts TEXT,  /* Store concepts as JSON array string */
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                ''')
                logging.info("Created denormalized 'publications' table")
                
                # Create index on year for search efficiency
                cursor.execute('CREATE INDEX idx_pub_year ON publications(year)')
                cursor.execute('CREATE INDEX idx_pub_url ON publications(publication_url(255))')
            else:
                logging.info("Table 'publications' already exists, skipping creation")
            
            cursor.close()
            conn.commit()
            logging.info("Database tables setup completed successfully.")
        except mysql.connector.Error as err:
            logging.error(f"Error creating database tables: {err}")
            raise
    
    def save_publication(self, publication_data):
        """Save a publication to the database."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            
            # Convert concepts list to JSON string
            concepts = publication_data.get('concepts', [])
            concepts_json = json.dumps(concepts) if concepts else '[]'
            
            # Insert publication data with concepts field - use ON DUPLICATE KEY UPDATE for MySQL
            query = '''
            INSERT INTO publications (
                title, authors, date, year, publication_url, journal, volume, issue,
                pages, number_of_pages, publication_type_family, publication_type_parent,
                publication_type_classification, peer_reviewed, concepts
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                title = VALUES(title),
                authors = VALUES(authors),
                date = VALUES(date),
                year = VALUES(year),
                journal = VALUES(journal),
                volume = VALUES(volume),
                issue = VALUES(issue),
                pages = VALUES(pages),
                number_of_pages = VALUES(number_of_pages),
                publication_type_family = VALUES(publication_type_family),
                publication_type_parent = VALUES(publication_type_parent),
                publication_type_classification = VALUES(publication_type_classification),
                peer_reviewed = VALUES(peer_reviewed),
                concepts = VALUES(concepts)
            '''
            
            values = (
                publication_data.get('title'),
                publication_data.get('authors'),
                publication_data.get('date'),
                publication_data.get('year'),
                publication_data.get('publication_url'),
                publication_data.get('journal'),
                publication_data.get('volume'),
                publication_data.get('issue'),
                publication_data.get('pages'),
                publication_data.get('number_of_pages'),
                publication_data.get('publication_type_family'),
                publication_data.get('publication_type_parent'),
                publication_data.get('publication_type_classification'),
                publication_data.get('peer_reviewed'),
                concepts_json
            )
            
            cursor.execute(query, values)
            
            # Get the ID of the inserted or updated publication
            publication_id = cursor.lastrowid
            
            # If the publication was already in the database, get its ID
            if not publication_id:
                cursor.execute(
                    'SELECT id FROM publications WHERE publication_url = %s',
                    (publication_data.get('publication_url'),)
                )
                row = cursor.fetchone()
                if row:
                    publication_id = row['id']
            
            conn.commit()
            cursor.close()
            logging.info(f"Saved publication: {publication_data.get('title')}")
            return publication_id
        except mysql.connector.Error as err:
            logging.error(f"Error saving publication: {err}")
            if conn:
                conn.rollback()
            return None
    
    def save_publications(self, publications):
        """Save multiple publications to the database."""
        saved_count = 0
        for publication in publications:
            if self.save_publication(publication):
                saved_count += 1
        return saved_count
