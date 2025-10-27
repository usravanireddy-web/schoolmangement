import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    DATABASE_HOST = os.getenv("DATABASE_HOST", "localhost")
    DATABASE_USER = os.getenv("DATABASE_USER", "root")
    DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "12345")
    DATABASE_NAME = os.getenv("DATABASE_NAME", "school_management")

settings = Settings()