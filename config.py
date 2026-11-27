"""Configuration centrale du prototype NEXA."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "nexa.db"
DOCS_PATH = ROOT / "docs"
REFERENCE_DATE = "2026-12-07"
MAX_ROWS = 20
LOG_PATH = ROOT / "audit_technique.jsonl"

