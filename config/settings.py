"""Environment-aware settings.

Pick the environment with `--env <name>` (or the CSTORE_ENV variable); default is qa.
Names: qa, staging, prod1, prod2, prod3, ampm.

Per environment, `.env` may define (ENV = QA, STAGING, PROD1, PROD2, PROD3, AMPM):
    CSTORE_<ENV>_URL        base URL of the portal, e.g. https://host:8444  (required, no default)
    CSTORE_<ENV>_USERNAME   login for that environment  (required, no fallback)
    CSTORE_<ENV>_PASSWORD   password                    (required, no fallback)
    CSTORE_<ENV>_PROGRAM    program to select           (required per environment, no fallback)
"""
import os
from dotenv import load_dotenv

load_dotenv()

ENVIRONMENTS = ("qa", "staging", "prod1", "prod2", "prod3", "ampm")
# environments where creating offers/promotions is blocked unless --allow-prod is passed
PROTECTED_ENVIRONMENTS = ("prod1", "prod2", "prod3", "ampm")

ENV = os.getenv("CSTORE_ENV", "qa").strip().lower()
if ENV not in ENVIRONMENTS:
    raise ValueError(f"Unknown environment {ENV!r}. Choose one of: {', '.join(ENVIRONMENTS)}")


def _env(name, default=""):
    """CSTORE_<ENV>_<name> first, then the generic fallback passed as default."""
    return os.getenv(f"CSTORE_{ENV.upper()}_{name}") or default   # blank in .env = not set


_base = _env("URL").rstrip("/")   # per environment only, no default
if not _base:
    raise ValueError(f"No URL for environment {ENV!r}: set CSTORE_{ENV.upper()}_URL in .env")

BASE_URL = f"{_base}/#/login"
HOME_URL = f"{_base}/#/home"
TIMEOUT = 30 if ENV == "staging" else 15   # staging pages render slowly (login field > 15 s)
USERNAME = _env("USERNAME")   # per environment only, no fallback
PASSWORD = _env("PASSWORD")

# Program to select after login
PROGRAM_NAME = _env("PROGRAM")   # per environment only (CSTORE_<ENV>_PROGRAM); no default

# --- environment-specific behaviour (keep QA untouched; add flags here per environment) ---
# staging shows the program as "Welcome to Test" while the dropdown says "test [ID:...]"
PROGRAM_HEADING_IGNORE_CASE = ENV == "staging"
# staging leaves the calendar's transparent backdrop up after a date is picked, covering the next click
CLOSE_OVERLAYS_AFTER_DATE = ENV == "staging"
# staging names some dropdown options differently from QA: test-data name -> option text on that environment
OPTION_ALIASES = {"Brand Dollar": "Pm Brand Dollar"} if ENV == "staging" else {}
# staging: some optional dropdowns (e.g. Referral Benefit Currency Credits) have no options; skip instead of failing
SKIP_SELECT_WITHOUT_OPTIONS = ENV == "staging"
# staging sometimes never finishes loading a page: give up after 60 s and retry (QA: browser default, no retry)
PAGE_LOAD_TIMEOUT = 60 if ENV == "staging" else None
PAGE_LOAD_RETRIES = 3 if ENV == "staging" else 1
