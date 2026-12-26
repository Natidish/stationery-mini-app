import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
SUPABASE_DB_URL = os.getenv("SUPABASE_DB_URL", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").strip().rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "stationery_webhook_secret").strip()
PORT = int(os.getenv("PORT", "10000"))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing.")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing.")

if not SUPABASE_DB_URL:
    raise ValueError("SUPABASE_DB_URL is missing.")

if not WEBHOOK_URL:
    raise ValueError("WEBHOOK_URL is missing (e.g. https://your-service.onrender.com).")
