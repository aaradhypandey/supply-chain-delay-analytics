"""Central paths and schema used by the pipeline and dashboard."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATA_FILE = DATA_DIR / "sample_orders.csv"
DEFAULT_DATABASE_FILE = DATA_DIR / "supply_chain.db"

REQUIRED_COLUMNS = {
    "order_id",
    "order_date",
    "promised_date",
    "actual_delivery_date",
    "product_category",
    "region",
    "shipping_mode",
    "quantity",
    "unit_price",
    "unit_cost",
}

