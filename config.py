import os
from dotenv import load_dotenv

load_dotenv()

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = "claude-opus-4-5"

# Market Data
POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")

# News
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

# Reddit
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "FinanceNewsletter/1.0")

# Email Delivery
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
NEWSLETTER_FROM_EMAIL = os.getenv("NEWSLETTER_FROM_EMAIL")
NEWSLETTER_TO_EMAIL = os.getenv("NEWSLETTER_TO_EMAIL", "eoconno9@vols.utk.edu")

# Paths
import pathlib
PROJECT_ROOT = pathlib.Path(__file__).parent
DATA_OUTPUTS_DIR = PROJECT_ROOT / "data" / "outputs"
TMP_DIR = PROJECT_ROOT / ".tmp"

DATA_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)
