"""Repository paths used across the package."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
COMPANY_DIR = DATA_DIR / "company"
