import mysql.connector
from config import settings
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.host = settings.DATABASE_HOST
        self.user = settings.DATABASE_USER
        self.password = settings.DATABASE_PASSWORD
        self.database = settings.DATABASE_NAME
        self.connection = None

    def get_connection(self):
        try:
            if self.connection is None or not self.connection.is_connected():
                self.connection = mysql.connector.connect(
                    host=self.host,
                    user=self.user,
                    password=self.password,
                    database=self.database
                )
                logger.info("✅ Database connection established")
            return self.connection
        except mysql.connector.Error as e:
            logger.error(f"❌ Database connection failed: {e}")
            raise e

    def close_connection(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()
            self.connection = None
            logger.info("✅ Database connection closed")

# Global database instance
db = Database()