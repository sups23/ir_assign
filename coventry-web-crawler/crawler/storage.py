import mysql.connector
import logging
from .database import Database

class Storage:
    def __init__(self, storage_type=None, config=None):
        """
        Initialize the storage interface.
        
        Args:
            storage_type: Type of storage (parameter kept for backwards compatibility)
            config: Optional database configuration
        """
        # Ignore storage_type parameter but keep it for backward compatibility
        self.db = Database(config)
        logging.info("Storage initialized with database connection")
    
    def save_publications(self, publications):
        """Save multiple publications to the database."""
        return self.db.save_publications(publications)
    
    def save_publication(self, publication):
        """Save a single publication to the database."""
        return self.db.save_publication(publication)
    
    def close(self):
        """Close the database connection."""
        self.db.close()
        logging.info("Storage database connection closed")