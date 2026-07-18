"""Agent config — read from the environment. Mock mode kicks in automatically
when Oxylabs credentials are absent, so the agent works with zero credits."""
import os
from pathlib import Path

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

OXYLABS_USERNAME = os.getenv("OXYLABS_USERNAME", "")
OXYLABS_PASSWORD = os.getenv("OXYLABS_PASSWORD", "")
OXYLABS_URL = "https://realtime.oxylabs.io/v1/queries"
OXYLABS_MOCK = (
    os.getenv("OXYLABS_MOCK", "").lower() == "true"
    or not (OXYLABS_USERNAME and OXYLABS_PASSWORD)
)

MARKETPLACES = {
    "in": {"label": "India · amazon.in", "currency": "INR"},
    "com": {"label": "United States · amazon.com", "currency": "USD"},
    "co.uk": {"label": "United Kingdom · amazon.co.uk", "currency": "GBP"},
    "de": {"label": "Germany · amazon.de", "currency": "EUR"},
    "ca": {"label": "Canada · amazon.ca", "currency": "CAD"},
    "com.au": {"label": "Australia · amazon.com.au", "currency": "AUD"},
    "ae": {"label": "UAE · amazon.ae", "currency": "AED"},
    "co.jp": {"label": "Japan · amazon.co.jp", "currency": "JPY"},
}

AMAZON_DOMAIN = os.getenv("AMAZON_DOMAIN", "in")
if AMAZON_DOMAIN not in MARKETPLACES:
    AMAZON_DOMAIN = "in"

FIXTURES_DIR = Path(__file__).parent / "fixtures"
# Cloud Run has an ephemeral, writable /tmp only.
DOWNLOADS_DIR = Path(os.getenv("DOWNLOADS_DIR", "/tmp/mp-downloads"))
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
