# Bank Credit Card RFM Segmentation & Default Risk Pipeline (SQL + Python)

An end-to-end banking analytics pipeline that builds a relational SQLite database of 500 credit cardholders and 3,500 transactions, applying **RFM (Recency, Frequency, Monetary) segmentation**, **SQL window functions**, and **credit utilization risk scoring**.

## Business Objectives
1. **Customer Value Segmentation (RFM):** Classify cardholders into `Champions`, `Loyal Active`, `Regular Spenders`, and `At-Risk / Dormant` cohorts based on transaction recency, frequency, and 6-month spend.
2. **Credit Default Early Warning:** Flag accounts with `2+ missed payments` or `>75% monthly credit utilization` into an actionable risk watchlist (`credit_risk_watchlist.csv`).
3. **Category Wallet Share:** Calculate percentage spend distribution across merchant categories using SQL window functions (`SUM() OVER ()`).

## Database Schema (`credit_card_analytics.db`)
- **`cardholders`**: `customer_id` (PK), `city`, `card_tier`, `credit_limit_inr`, `missed_payments_6m`
- **`card_transactions`**: `txn_id` (PK), `customer_id` (FK), `txn_date`, `merchant_category`, `amount_inr`

## Tech Stack
- **SQL (SQLite3):** Multi-CTE pipelines, `LEFT JOIN`s, `julianday()` date arithmetic, `CASE WHEN` segmentation, and `OVER ()` window functions.
- **Python (Pandas & Matplotlib):** Automated SQL execution, risk watchlist export, and dual-panel executive visualization.

## How to Run
```bash
pip install pandas matplotlib
python rfm_risk_pipeline.py