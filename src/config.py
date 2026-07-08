import os
from pathlib import Path
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent

# Load .env ở root project
load_dotenv(ROOT_DIR / ".env")


# =========================
# Google Sheet config
# =========================

GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "").strip()

WORKSHEET_NAME = os.getenv("WORKSHEET_NAME", "08-07-2026").strip()

TEMPLATE_WORKSHEET_NAME = os.getenv(
    "TEMPLATE_WORKSHEET_NAME",
    "TEMPLATE"
).strip()

START_ROW = int(os.getenv("START_ROW", "4"))

SERVICE_ACCOUNT_FILE = ROOT_DIR / os.getenv(
    "SERVICE_ACCOUNT_FILE",
    "credentials/service_account.json"
)


# =========================
# Parser / VLM config
# =========================

# stub = parser giả lập để test flow
# vlm = dùng model vision-language thật
PARSER_MODE = os.getenv("PARSER_MODE", "stub").strip().lower()

VLM_MODEL_ID = os.getenv(
    "VLM_MODEL_ID",
    "Qwen/Qwen2.5-VL-3B-Instruct"
).strip()


# =========================
# Gradio config
# =========================

GRADIO_SERVER_NAME = os.getenv(
    "GRADIO_SERVER_NAME",
    "127.0.0.1"
).strip()

GRADIO_SERVER_PORT = int(os.getenv("GRADIO_SERVER_PORT", "7860"))

GRADIO_SHARE = os.getenv(
    "GRADIO_SHARE",
    "false"
).strip().lower() in ["1", "true", "yes", "y"]


def validate_config():
    if not GOOGLE_SHEET_ID:
        raise ValueError("Missing GOOGLE_SHEET_ID in .env")

    if not WORKSHEET_NAME:
        raise ValueError("Missing WORKSHEET_NAME in .env")

    if PARSER_MODE not in ["stub", "vlm"]:
        raise ValueError(
            f"Invalid PARSER_MODE={PARSER_MODE}. Use 'stub' or 'vlm'."
        )

    if not SERVICE_ACCOUNT_FILE.exists():
        raise FileNotFoundError(
            f"Service account file not found: {SERVICE_ACCOUNT_FILE}"
        )