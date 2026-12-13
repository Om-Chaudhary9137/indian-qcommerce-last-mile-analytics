import sys
from pathlib import Path
import numpy as np
import pandas as pd

# Ensure project root is in sys.path even if 'src/pipeline.py' is executed directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import to_snake_case


class QCommerceETLPipeline:
    """
    Production-grade Pure Pandas ETL Pipeline for Indian Quick-Commerce Data.
    Transforms raw CSVs into clean, Star Schema Parquet tables ready for
    EDA, FastAPI serving, and Power BI modeling.
    """

    def __init__(self, raw_dir: Path | str | None = None, processed_dir: Path | str | None = None):
        self.raw_dir = Path(raw_dir) if raw_dir else PROJECT_ROOT / "data" / "raw"
        self.processed_dir = Path(processed_dir) if processed_dir else PROJECT_ROOT / "data" / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.processed_tables: dict[str, pd.DataFrame] = {}

    def _standardize_base(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply snake_case column naming and strip leading/trailing whitespace."""
        df = df.copy()
        df.columns = [to_snake_case(col) for col in df.columns]
        for col in df.select_dtypes(include=["object", "string"]).columns:
            df[col] = df[col].astype("string").str.strip()
        return df

    def _clean_dark_stores(self) -> pd.DataFrame:
        """Transform dark_store_locations.csv -> dim_dark_stores.parquet."""
        df = pd.read_csv(self.raw_dir / "dark_store_locations.csv", low_memory=False)
        df = self._standardize_base(df)

        df["city"] = df["city"].str.title()
        df["locality"] = df["locality"].str.title()

        df["riders_per_ev_dock"] = (
            df["active_rider_count"] / df["ev_charging_dock_count"].replace(0, np.nan)
        ).round(2)

        return df.drop_duplicates(subset=["dark_store_id"]).reset_index(drop=True)

    def _clean_skus(self) -> pd.DataFrame:
        """Transform quick_commerce_skus.csv -> dim_skus.parquet."""
        df = pd.read_csv(self.raw_dir / "quick_commerce_skus.csv", low_memory=False)
        df = self._standardize_base(df)

        for col in ["category", "sub_category", "brand", "platform", "city"]:
            df[col] = df[col].str.title()

        df["is_out_of_stock"] = df["is_out_of_stock"].astype(bool)
        df["effective_discount_pct"] = (
            (df["mrp_inr"] - df["discounted_price_inr"]) / df["mrp_inr"].replace(0, np.nan) * 100
        ).round(2)

        return df.drop_duplicates(subset=["sku_id"]).reset_index(drop=True)

    def _clean_deliveries(self) -> pd.DataFrame:
        """Transform last_mile_deliveries.csv -> fact_deliveries.parquet."""
        df = pd.read_csv(self.raw_dir / "last_mile_deliveries.csv", low_memory=False)
        df = self._standardize_base(df)

        for col in ["city", "weather_condition", "vehicle_type", "delay_category"]:
            df[col] = df[col].str.title()

        df["order_timestamp"] = pd.to_datetime(df["order_timestamp"], errors="coerce")
        df["order_date"] = df["order_timestamp"].dt.normalize()

        df["is_sla_breached"] = np.where(
            df["actual_delivery_time_mins"] > df["promised_eta_mins"], 1, 0
        )

        bins = [0, 1.0, 2.0, 3.0, 5.0, 100.0]
        labels = ["0-1 km", "1-2 km", "2-3 km", "3-5 km", "5+ km"]
        df["distance_bucket"] = pd.cut(df["distance_km"], bins=bins, labels=labels).astype("string")

        return df.drop_duplicates(subset=["order_id"]).reset_index(drop=True)

    def _clean_ev_fleet(self) -> pd.DataFrame:
        """Transform ev_fleet_trips.csv -> fact_ev_telemetry.parquet."""
        df = pd.read_csv(self.raw_dir / "ev_fleet_trips.csv", low_memory=False)
        df = self._standardize_base(df)

        df["vehicle_type"] = df["vehicle_type"].str.title()
        df["charging_stop_required"] = df["charging_stop_required"].astype(bool)

        df["soc_drop_pct"] = (df["start_soc_pct"] - df["end_soc_pct"]).round(2)
        df["km_per_kwh"] = (
            df["distance_covered_km"] / df["energy_consumed_kwh"].replace(0, np.nan)
        ).round(2)
        df["is_low_end_battery"] = np.where(df["end_soc_pct"] < 20.0, 1, 0)

        return df.drop_duplicates(subset=["trip_id"]).reset_index(drop=True)

    def run(self) -> dict[str, pd.DataFrame]:
        """Execute full ETL pipeline and write Snappy Parquet files."""
        self.processed_tables = {
            "dim_dark_stores": self._clean_dark_stores(),
            "dim_skus": self._clean_skus(),
            "fact_deliveries": self._clean_deliveries(),
            "fact_ev_telemetry": self._clean_ev_fleet(),
        }

        for table_name, df in self.processed_tables.items():
            output_file = self.processed_dir / f"{table_name}.parquet"
            df.to_parquet(output_file, engine="pyarrow", compression="snappy", index=False)
            print(f"Saved {table_name}.parquet -> {df.shape[0]:,} rows x {df.shape[1]} cols")

        return self.processed_tables


if __name__ == "__main__":
    pipeline = QCommerceETLPipeline()
    pipeline.run()
