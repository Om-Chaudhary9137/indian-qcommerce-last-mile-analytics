import sys
from pathlib import Path
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


class TestStarSchemaDataQuality:
    """
    Automated Data Quality & Referential Integrity Test Suite
    validating processed Parquet files before FastAPI / Power BI ingestion.
    """

    @pytest.fixture(scope="class")
    @classmethod
    def tables(cls) -> dict[str, pd.DataFrame]:
        """Load all 4 Star Schema Parquet files once per test class."""
        return {
            "dim_dark_stores": pd.read_parquet(PROCESSED_DIR / "dim_dark_stores.parquet"),
            "dim_skus": pd.read_parquet(PROCESSED_DIR / "dim_skus.parquet"),
            "fact_deliveries": pd.read_parquet(PROCESSED_DIR / "fact_deliveries.parquet"),
            "fact_ev_telemetry": pd.read_parquet(PROCESSED_DIR / "fact_ev_telemetry.parquet"),
        }

    def test_parquet_files_not_empty(self, tables):
        """Verify all 4 Star Schema tables exist and contain expected row counts."""
        assert len(tables["dim_dark_stores"]) == 36
        assert len(tables["dim_skus"]) == 50_000
        assert len(tables["fact_deliveries"]) == 100_000
        assert len(tables["fact_ev_telemetry"]) == 50_000

    def test_primary_keys_unique_and_not_null(self, tables):
        """Enforce 100% uniqueness & zero nulls on Primary Keys for Power BI 1-to-Many joins."""
        pk_map = {
            "dim_dark_stores": "dark_store_id",
            "dim_skus": "sku_id",
            "fact_deliveries": "order_id",
            "fact_ev_telemetry": "trip_id",
        }
        for table_name, pk_col in pk_map.items():
            df = tables[table_name]
            assert df[pk_col].isna().sum() == 0, f"Null PK found in {table_name}.{pk_col}"
            assert df[pk_col].nunique() == len(df), f"Duplicate PK found in {table_name}.{pk_col}"

    def test_referential_integrity_deliveries_to_stores(self, tables):
        """Ensure 100% of orders in fact_deliveries map to a valid dark_store_id."""
        fact_df = tables["fact_deliveries"]
        dim_df = tables["dim_dark_stores"]
        orphan_count = (~fact_df["dark_store_id"].isin(dim_df["dark_store_id"])).sum()
        assert orphan_count == 0, f"Found {orphan_count} orphan dark_store_id records!"

    def test_snake_case_column_compliance(self, tables):
        """Confirm every column across all Parquet tables strictly follows snake_case."""
        for table_name, df in tables.items():
            for col in df.columns:
                assert col == col.lower(), f"Uppercase letter in {table_name}.{col}"
                assert " " not in col, f"Space found in {table_name}.{col}"

    def test_business_metric_bounds(self, tables):
        """Validate domain rules: positive delivery times, valid ratings, and 0-100% EV battery."""
        del_df = tables["fact_deliveries"]
        ev_df = tables["fact_ev_telemetry"]

        assert (del_df["actual_delivery_time_mins"] > 0).all()
        assert del_df["customer_rating"].between(1.0, 5.0).all()
        assert set(del_df["is_sla_breached"].unique()).issubset({0, 1})
        assert ev_df["start_soc_pct"].between(0, 100).all()
        assert ev_df["end_soc_pct"].between(0, 100).all()
