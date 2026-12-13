import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class QCommerceAnalyzer:
    """
    OOP Analytics Engine for Indian Quick-Commerce Last-Mile Operations.
    Computes executive KPIs, bottleneck breakdowns, EV efficiency, and SKU stockouts.
    """

    def __init__(self, processed_dir: Path | str | None = None):
        self.processed_dir = Path(processed_dir) if processed_dir else PROJECT_ROOT / "data" / "processed"
        self.dim_stores = pd.read_parquet(self.processed_dir / "dim_dark_stores.parquet")
        self.dim_skus = pd.read_parquet(self.processed_dir / "dim_skus.parquet")
        self.fact_deliveries = pd.read_parquet(self.processed_dir / "fact_deliveries.parquet")
        self.fact_ev = pd.read_parquet(self.processed_dir / "fact_ev_telemetry.parquet")

        # Enrich fact_deliveries with dark store metadata using a safe Left Join
        self.deliveries_enriched = self.fact_deliveries.merge(
            self.dim_stores.drop(columns=["city"]),
            on="dark_store_id",
            how="left",
        )

    def get_executive_kpis(self) -> dict[str, float | int]:
        """Calculate top-level KPIs to cross-verify Power BI DAX cards."""
        df = self.deliveries_enriched
        return {
            "total_orders": int(len(df)),
            "total_dark_stores": int(self.dim_stores["dark_store_id"].nunique()),
            "avg_delivery_mins": round(float(df["actual_delivery_time_mins"].mean()), 2),
            "median_delivery_mins": round(float(df["actual_delivery_time_mins"].median()), 2),
            "p90_delivery_mins": round(float(df["actual_delivery_time_mins"].quantile(0.90)), 2),
            "sla_breach_pct": round(float(df["is_sla_breached"].mean() * 100), 2),
            "avg_customer_rating": round(float(df["customer_rating"].mean()), 2),
            "sku_stockout_pct": round(float(self.dim_skus["is_out_of_stock"].mean() * 100), 2),
        }

    def analyze_by_dimension(self, group_col: str) -> pd.DataFrame:
        """Generic group-by analyzer for City, Weather, Vehicle Type, or Distance Bucket."""
        df = self.deliveries_enriched
        summary = (
            df.groupby(group_col, dropna=False)
            .agg(
                total_orders=("order_id", "count"),
                avg_delivery_mins=("actual_delivery_time_mins", "mean"),
                avg_delay_mins=("delivery_delay_mins", "mean"),
                sla_breach_pct=("is_sla_breached", lambda s: s.mean() * 100),
                avg_rating=("customer_rating", "mean"),
            )
            .reset_index()
            .sort_values(by="sla_breach_pct", ascending=False)
        )
        return summary.round(2)

    def get_store_pareto_ranking(self) -> pd.DataFrame:
        """Rank all 36 dark stores by late delivery volume & cumulative Pareto contribution."""
        df = self.deliveries_enriched
        store_df = (
            df.groupby(["dark_store_id", "city", "locality", "active_rider_count", "avg_order_packing_time_mins"])
            .agg(
                total_orders=("order_id", "count"),
                late_orders=("is_sla_breached", "sum"),
                sla_breach_pct=("is_sla_breached", lambda s: s.mean() * 100),
                avg_delivery_mins=("actual_delivery_time_mins", "mean"),
            )
            .reset_index()
            .sort_values(by="late_orders", ascending=False)
        )
        store_df["cum_late_orders_pct"] = (
            store_df["late_orders"].cumsum() / store_df["late_orders"].sum() * 100
        ).round(2)
        return store_df.round(2)

    def analyze_ev_fleet(self) -> pd.DataFrame:
        """Summarize EV energy efficiency, battery drain, and CO2 savings by vehicle type."""
        return (
            self.fact_ev.groupby("vehicle_type")
            .agg(
                total_trips=("trip_id", "count"),
                avg_distance_km=("distance_covered_km", "mean"),
                avg_payload_kg=("payload_weight_kg", "mean"),
                avg_soc_drop_pct=("soc_drop_pct", "mean"),
                avg_km_per_kwh=("km_per_kwh", "mean"),
                low_battery_trip_pct=("is_low_end_battery", lambda s: s.mean() * 100),
                total_co2_saved_kg=("co2_saved_kg_vs_ice", "sum"),
            )
            .reset_index()
            .round(2)
        )

    def analyze_sku_stockouts(self) -> pd.DataFrame:
        """Analyze stockout rates and discount depth across Quick-Commerce Platforms & Categories."""
        return (
            self.dim_skus.groupby(["platform", "category"])
            .agg(
                total_skus=("sku_id", "count"),
                stockout_pct=("is_out_of_stock", lambda s: s.mean() * 100),
                avg_mrp_inr=("mrp_inr", "mean"),
                avg_discount_pct=("effective_discount_pct", "mean"),
            )
            .reset_index()
            .sort_values(by="stockout_pct", ascending=False)
            .round(2)
        )


    
if __name__ == "__main__":
    analyzer = QCommerceAnalyzer()

    print("=== EXECUTIVE KPIs ===")
    for k, v in analyzer.get_executive_kpis().items():
        print(f" - {k:<24}: {v:,}" if isinstance(v, int) else f" - {k:<24}: {v}")

    print("\n=== CITY SLA BREAKDOWN ===")
    print(analyzer.analyze_by_dimension("city").to_string(index=False))

    print("\n=== TOP 5 WORST DARK STORES (PARETO) ===")
    print(analyzer.get_store_pareto_ranking().head(5).to_string(index=False))

    print("\n=== EV FLEET SUMMARY ===")
    print(analyzer.analyze_ev_fleet().to_string(index=False))
