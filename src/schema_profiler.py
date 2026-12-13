import sys
from pathlib import Path
import pandas as pd

# Ensure project root is always in sys.path (works for both direct run & Jupyter import)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import to_snake_case


class SchemaProfiler:
    """
    OOP Data Profiler to inspect raw CSV schemas, standardize column names
    to snake_case, and verify Primary/Foreign Key integrity before ETL.
    """

    def __init__(self, raw_dir: Path | str | None = None):
        self.raw_dir = Path(raw_dir) if raw_dir else PROJECT_ROOT / "data" / "raw"
        self.tables: dict[str, pd.DataFrame] = {}
        self.profiles: dict[str, pd.DataFrame] = {}

    def load_all_csvs(self) -> dict[str, pd.DataFrame]:
        """Load all CSVs from raw_dir into memory using low_memory=False."""
        csv_files = sorted(self.raw_dir.glob("*.csv"))
        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in {self.raw_dir.resolve()}")

        for file_path in csv_files:
            self.tables[file_path.stem] = pd.read_csv(file_path, low_memory=False)
        return self.tables

    def generate_schema_report(self, table_name: str) -> pd.DataFrame:
        """Create a structured Pandas DataFrame summarizing column metadata and snake_case mapping."""
        if table_name not in self.tables:
            raise KeyError(f"Table '{table_name}' not loaded. Call load_all_csvs() first.")

        df = self.tables[table_name]
        report_rows = []
        for col in df.columns:
            report_rows.append(
                {
                    "raw_column": col,
                    "snake_case_column": to_snake_case(col),
                    "dtype": str(df[col].dtype),
                    "null_pct": round(df[col].isna().mean() * 100, 2),
                    "unique_count": df[col].nunique(dropna=True),
                    "is_unique_pk": df[col].nunique(dropna=False) == len(df),
                }
            )

        report_df = pd.DataFrame(report_rows)
        self.profiles[table_name] = report_df
        return report_df

    def check_referential_integrity(
        self, fact_table: str, dim_table: str, key_col: str
    ) -> float:
        """Verify what % of foreign keys in a Fact table exist in a Dimension table."""
        fact_df = self.tables[fact_table]
        dim_df = self.tables[dim_table]
        match_rate = fact_df[key_col].isin(dim_df[key_col]).mean() * 100
        return round(float(match_rate), 2)


if __name__ == "__main__":
    profiler = SchemaProfiler()
    tables = profiler.load_all_csvs()
    for name in tables:
        print(f"\n=== {name}.csv ===")
        print(profiler.generate_schema_report(name).to_string(index=False))
