
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

# Application configuration
APP_NAME = "AI E-Commerce Assistant"
APP_VERSION = "1.0.0"

# MongoDB configuration
MONGODB_URI = os.getenv("MONGODB_URI", "")
DATABASE_NAME = os.getenv("DATABASE_NAME", "ecommerce_assistant")

# Groq configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)

# Application settings
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
