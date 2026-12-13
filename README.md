# Indian Quick-Commerce Last-Mile Operations & EV Fleet Analytics

An end-to-end **Data Engineering & Business Intelligence portfolio project** analyzing **100,000+ last-mile deliveries**, **36 dark store hubs**, **50,000 EV fleet trips**, and **50,000 SKUs** across major Indian metros (Mumbai, Bengaluru, Delhi NCR, Pune, Hyderabad, and Chennai).

Built with **Object-Oriented Python (Pure Pandas)**, **Snappy-compressed Star Schema Parquet storage**, **automated `pytest` data quality gates**, and an interactive **3-page Power BI Executive Dashboard**.

---

## Architecture & Data Flow

```text
+--------------------+     +----------------------------------+     +-------------------------------+

|   Kaggle Raw CSVs  | --> |   OOP Pandas ETL Pipeline (src/) | --> | Star Schema Parquet (Snappy)  |
|   (data/raw/)      |     |  - SchemaProfiler (Step 0)       |     |  - fact_deliveries (100k)     |
|                    |     |  - QCommerceETLPipeline (Step 1) |     |  - fact_ev_telemetry (50k)    |
+--------------------+     |  - QCommerceAnalyzer (Step 2)    |     |  - dim_dark_stores (36)       |
                           +----------------------------------+     |  - dim_skus (50k)             |
                                                                    +---------------+---------------+
                                                                                    |
                                            +---------------------------------------+
                                            v                                       v
                           +----------------------------------+     +-------------------------------+

                           | Automated Quality Gate (tests/)  |     |  Power BI Desktop (.pbix)     |
                           |  - Pytest Schema & PK Checks     |     |  - Native Parquet Connector   |
                           |  - Referential Integrity (100%)  |     |  - DAX Measures & 3-Page UI   |
                           +----------------------------------+     +-------------------------------+
```

---

## Executive KPI Baseline & Key Business Insights

All metrics below were computed in Python (`src/analyzer.py`) and reconciled 1:1 with Power BI DAX measures:

| Metric | Value | Business Context |
| :--- | :---: | :--- |
| **Total Last-Mile Orders** | **100,000** | Across 6 Tier-1 Indian metro cities |
| **Active Dark Store Hubs** | **36** | 100% referential integrity match with orders |
| **Mean Delivery Time** | **10.11 mins** | Median: **9.10 mins** \| P90 Tail Latency: **16.40 mins** |
| **Overall SLA Breach Rate** | **22.23%** | Nearly 1 in 4 deliveries exceeds promised ETA |
| **Avg Customer Rating** | **4.77 / 5.0** | Drops to **4.75** in high-breach zones |
| **SKU Out-of-Stock Rate** | **8.02%** | Tracked across 50,000 SKUs and 4 platforms |
| **Total EV CO2 Saved** | **8,146.66 kg** | Across 50,000 2W Scooter & 3W Cargo EV trips |

### Root-Cause Findings & Strategic Recommendations

1. **Mumbai Bottleneck (25.57% SLA Breach):** Mumbai records the highest SLA breach rate (**25.57%**, avg **10.67 mins**) compared to top-performing **Chennai (20.35%**, avg **9.79 mins**).
2. **Hyper-Local Pareto Concentration:** **All 5 of the worst-performing dark stores nationally are in Mumbai**—`DS-111` (Malad West: **26.61%**), `DS-110` (Lower Parel: **26.10%**), `DS-108` (Powai: **25.81%**), `DS-112` (Thane: **25.69%**), and `DS-107` (Bandra West: **25.17%**)—driving **15.94%** of all late orders across India.
   * *Staffing vs. Warehouse Bottleneck:* `DS-107` (Bandra West) handles **2,753 orders** with only **18 active riders** (rider supply deficit), whereas `DS-108` (Powai) suffers from slow warehouse picking (**3.52 mins** avg packing time).
3. **EV Fleet Efficiency Split:** **2W EV Scooters** complete **84.5%** of trips (`42,274`) at **24.67 km/kWh**, while **3W Cargo EVs** haul **5.3x heavier payloads** (`70.20 kg` vs. `13.28 kg`) at **10.16 km/kWh** with **0.0%** low-battery (`<20%` SoC) incidents.

---

## Project Structure

```text
indian-qcommerce-last-mile-analytics/
│
├── data/
│   ├── raw/                            # Original Kaggle CSVs (Read-only)
│   └── processed/                      # Clean Star Schema Snappy Parquet tables
│       ├── dim_dark_stores.parquet
│       ├── dim_skus.parquet
│       ├── fact_deliveries.parquet
│       └── fact_ev_telemetry.parquet
│
├── docs/
│   ├── screenshots/                    # Power BI dashboard visuals
│   └── data_dictionary.md              # Star Schema ER diagram, PK/FK & DAX formulas
│
├── notebooks/
│   ├── 00_schema_profiling.ipynb       # Step 0: Raw schema & snake_case validation
│   ├── 01_etl_pipeline_run.ipynb       # Step 1: ETL execution & Parquet verification
│   └── 02_eda_and_insights.ipynb       # Step 2: Hypothesis-driven EDA & visualizations
│
├── src/
│   ├── __init__.py
│   ├── utils.py                        # Reusable helpers (to_snake_case, path resolver)
│   ├── schema_profiler.py              # OOP Class: SchemaProfiler
│   ├── pipeline.py                     # OOP Class: QCommerceETLPipeline
│   └── analyzer.py                     # OOP Class: QCommerceAnalyzer
│
├── tests/
│   └── test_data_quality.py            # Automated Pytest schema & business-rule gate
│
├── powerbi/
│   └── qcommerce_last_mile.pbix        # 3-Page Executive Power BI Report
│
├── requirements.txt
└── README.md
```

---

## Quickstart & Reproduction

```bash
# 1. Create virtual environment & install dependencies
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Run Step 0 Schema Profiler
python src/schema_profiler.py

# 3. Run Step 1 Pandas ETL -> Generate Star Schema Parquet files
python src/pipeline.py

# 4. Run Step 2 KPI & Bottleneck Analyzer
python src/analyzer.py

# 5. Run Step 3 Automated Data Quality Tests
pytest -v
```

### Connecting Power BI Desktop

1. Open `powerbi/qcommerce_last_mile.pbix` (or open a blank Power BI report).
2. Navigate to **Home -> Get Data -> Parquet** and load all 4 files from `data/processed/`.
3. Verify the **Star Schema** relationships (`dim_dark_stores[dark_store_id] 1 -> * fact_deliveries[dark_store_id]` and `dim_calendar[Date] 1 -> * fact_deliveries[order_date]`).

---

## Dashboard Preview

> *Add screenshots of your 3 Power BI report pages inside `docs/screenshots/` and link them below:*
> -`docs/screenshots/01_executive_overview.png` — Executive Last-Mile SLA & City Comparison
> -`docs/screenshots/02_dark_store_pareto.png` — Dark Store Bottleneck Map & Pareto Audit
> -`docs/screenshots/03_ev_fleet_and_skus.png` — EV Fleet Energy Efficiency & SKU Stockout Heatmap
