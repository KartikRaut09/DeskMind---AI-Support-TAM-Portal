import os

from dotenv import load_dotenv


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "gemini-3.6-flash")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or GROQ_API_KEY
OPENAI_MODEL = os.getenv("OPENAI_MODEL", GROQ_MODEL)
