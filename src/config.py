import os
from pathlib import Path
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")


GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "").strip()
WORKSHEET_NAME = os.getenv("WORKSHEET_NAME", "").strip()
PARSER_MODE = os.getenv("PARSER_MODE", "").strip()
TEMPLATE_WORKSHEET_NAME = os.getenv("TEMPLATE_WORKSHEET_NAME", "TEMPLATE").strip()
START_ROW = int(os.getenv("START_ROW", "4"))

SERVICE_ACCOUNT_FILE = ROOT_DIR / os.getenv(
    "SERVICE_ACCOUNT_FILE",
    "credentials/service_account.json"
)


def validate_config():
    if not GOOGLE_SHEET_ID:
        raise ValueError("Missing GOOGLE_SHEET_ID in .env")

    if not WORKSHEET_NAME:
        raise ValueError("Missing WORKSHEET_NAME in .env")

    if not SERVICE_ACCOUNT_FILE.exists():
        raise FileNotFoundError(
            f"Service account file not found: {SERVICE_ACCOUNT_FILE}"
        )