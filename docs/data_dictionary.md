# Data Dictionary & Star Schema Specification

## 1. Star Schema Entity-Relationship Model

```text
+-----------------------+           +---------------------------+           +--------------------+

|   dim_dark_stores     |           |      fact_deliveries      |           |    dim_calendar    |
|-----------------------|           |---------------------------|           |--------------------|
| PK: dark_store_id     | 1 ----- * | FK: dark_store_id         | * ----- 1 | PK: Date           |
|     city              |           | PK: order_id              |           |     Year           |
|     locality          |           | FK: order_date            |           |     Month          |
|     latitude          |           |     distance_km           |           |     Day_Name       |
|     longitude         |           |     distance_bucket       |           |     Is_Weekend     |
|     active_rider_count|           |     promised_eta_mins     |           +--------------------+
|     riders_per_ev_dock|           |     actual_delivery_mins  |
+-----------------------+           |     is_sla_breached       |

                                    |     customer_rating       |
+-----------------------+           +---------------------------+           +--------------------+

|  fact_ev_telemetry    |                                                   |      dim_skus      |
|-----------------------|                                                   |--------------------|
| PK: trip_id           |                                                   | PK: sku_id         |
|     vehicle_id        |                                                   |     platform       |
|     vehicle_type      |                                                   |     city           |
|     soc_drop_pct      |                                                   |     category       |
|     km_per_kwh        |                                                   |     mrp_inr        |
|     co2_saved_kg      |                                                   |     is_out_of_stock|
+-----------------------+                                                   +--------------------+
```

---

## 2. Processed Parquet Table Definitions

### `dim_dark_stores.parquet` (36 Rows)

| Column | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| `dark_store_id` | `string` | **Primary Key** | Unique identifier for each dark store hub (`DS-101` to `DS-136`) |
| `city` | `string` | Attribute | Metro city (`Mumbai`, `Bengaluru`, `Delhi Ncr`, `Pune`, `Hyderabad`, `Chennai`) |
| `locality` | `string` | Attribute | Neighborhood/micro-market name |
| `latitude` / `longitude` | `float64` | Geo | Coordinates for Power BI map visuals |
| `active_rider_count` | `int64` | Capacity | Active delivery partners assigned to the hub |
| `ev_charging_dock_count` | `int64` | Capacity | Available EV charging docks at the hub |
| `avg_order_packing_time_mins` | `float64` | Metric | Average warehouse picking & packing duration |
| `riders_per_ev_dock` | `float64` | **Engineered** | `active_rider_count / ev_charging_dock_count` (charging congestion proxy) |

### `fact_deliveries.parquet` (100,000 Rows)

| Column | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| `order_id` | `string` | **Primary Key** | Unique delivery transaction ID |
| `dark_store_id` | `string` | **Foreign Key** | Links to `dim_dark_stores[dark_store_id]` |
| `order_date` | `datetime64` | **Foreign Key** | Normalized midnight date linking to `dim_calendar[Date]` |
| `distance_km` | `float64` | Metric | Last-mile riding distance in kilometers |
| `distance_bucket` | `string` | **Engineered** | Binned radius (`0-1 km`, `1-2 km`, `2-3 km`, `3-5 km`, `5+ km`) |
| `promised_eta_mins` | `int64` | SLA Target | Customer-facing promised delivery SLA in minutes |
| `actual_delivery_time_mins` | `float64` | Metric | Total end-to-end delivery time in minutes |
| `is_sla_breached` | `int64` | **Engineered** | Binary flag: `1` if `actual_delivery_time_mins > promised_eta_mins`, else `0` |
| `customer_rating` | `float64` | Metric | Post-delivery customer rating (`1.0` to `5.0`) |

### `fact_ev_telemetry.parquet` (50,000 Rows)

| Column | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Primary Key** | Unique EV trip telemetry log ID |
| `vehicle_type` | `string` | Attribute | `2W Ev Scooter` or `3W Cargo Ev` |
| `soc_drop_pct` | `float64` | **Engineered** | State-of-Charge battery drop (`start_soc_pct - end_soc_pct`) |
| `km_per_kwh` | `float64` | **Engineered** | Energy efficiency (`distance_covered_km / energy_consumed_kwh`) |
| `is_low_end_battery` | `int64` | **Engineered** | Binary flag: `1` if `end_soc_pct < 20.0%`, else `0` |
| `co2_saved_kg_vs_ice` | `float64` | ESG Metric | Estimated CO2 emissions saved compared to petrol vehicles |

### `dim_skus.parquet` (50,000 Rows)

| Column | Data Type | Key / Role | Description |
| :--- | :--- | :--- | :--- |
| `sku_id` | `string` | **Primary Key** | Unique product catalog ID |
| `platform` | `string` | Attribute | Quick-commerce app (`Zepto`, `Blinkit`, `Swiggy Instamart`, etc.) |
| `category` / `sub_category` | `string` | Hierarchy | Product classification hierarchy |
| `is_out_of_stock` | `bool` | Availability | Stockout status flag |
| `effective_discount_pct` | `float64` | **Engineered** | `(mrp_inr - discounted_price_inr) / mrp_inr * 100` |
