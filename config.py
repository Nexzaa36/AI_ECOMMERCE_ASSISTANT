
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Application configuration
APP_NAME = "AI E-Commerce Assistant"
APP_VERSION = "1.0.0"

# MongoDB configuration
MONGODB_URI = os.getenv("MONGODB_URI", "")
DATABASE_NAME = os.getenv("DATABASE_NAME", "ecommerce_assistant")

# Hugging Face configuration
HF_API_TOKEN = os.getenv("HF_API_TOKEN", "")
HF_MODEL = os.getenv("HF_MODEL", "")

# Application settings
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
