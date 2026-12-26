import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
DB_PATH = os.getenv("DB_PATH", "stationery_bot.db").strip()

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing. Set it in environment variables or .env file.")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing. Set it in environment variables or .env file.")
