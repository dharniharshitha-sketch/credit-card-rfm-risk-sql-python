import sqlite3
import random
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. BUILD RELATIONAL BANKING DATABASE (SQLite)
# ---------------------------------------------------------
conn = sqlite3.connect("credit_card_analytics.db")
cursor = conn.cursor()

cursor.executescript("""
DROP TABLE IF EXISTS cardholders;
DROP TABLE IF EXISTS card_transactions;

CREATE TABLE cardholders (
    customer_id INTEGER PRIMARY KEY,
    city TEXT,
    card_tier TEXT,
    credit_limit_inr REAL,
    missed_payments_6m INTEGER
);

CREATE TABLE card_transactions (
    txn_id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    txn_date TEXT,
    merchant_category TEXT,
    amount_inr REAL,
    FOREIGN KEY (customer_id) REFERENCES cardholders(customer_id)
);
""")

# ---------------------------------------------------------
# 2. POPULATE REALISTIC DATA (500 Cardholders, 3,500 Txns)
# ---------------------------------------------------------
random.seed(2026)
cities = ["Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune"]
tiers = {"Silver": 50000.0, "Gold": 150000.0, "Platinum": 400000.0}
categories = ["Groceries", "Dining", "Fuel", "Travel", "Electronics", "Utilities"]

cardholders_data = []
for cid in range(1, 501):
    city = random.choice(cities)
    tier = random.choices(list(tiers.keys()), weights=[0.50, 0.35, 0.15])[0]
    limit_inr = tiers[tier]
    missed = random.choices([0, 1, 2, 3], weights=[0.72, 0.16, 0.08, 0.04])[0]
    cardholders_data.append((cid, city, tier, limit_inr, missed))

snapshot_date = datetime(2026, 12, 14)
txns_data = []
for tid in range(1, 3501):
    cid = random.randint(1, 500)
    days_ago = random.randint(0, 180)
    t_date = (snapshot_date - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    cat = random.choice(categories)
    # Realistic spend distribution
    amt = round(random.uniform(250, 18000), 2)
    txns_data.append((tid, cid, t_date, cat, amt))

cursor.executemany("INSERT INTO cardholders VALUES (?, ?, ?, ?, ?);", cardholders_data)
cursor.executemany("INSERT INTO card_transactions VALUES (?, ?, ?, ?, ?);", txns_data)
conn.commit()

# ---------------------------------------------------------
# 3. ANALYTICAL SQL QUERIES (Window Functions, CTEs, CASE)
# ---------------------------------------------------------

# Query A: RFM Metrics & Credit Utilization per Customer
query_rfm = """
WITH CustomerActivity AS (
    SELECT 
        c.customer_id,
        c.city,
        c.card_tier,
        c.credit_limit_inr,
        c.missed_payments_6m,
        CAST(julianday('2026-12-14') - julianday(MAX(t.txn_date)) AS INTEGER) AS recency_days,
        COUNT(t.txn_id) AS frequency_txns,
        ROUND(COALESCE(SUM(t.amount_inr), 0), 2) AS monetary_spend_6m
    FROM cardholders c
    LEFT JOIN card_transactions t ON c.customer_id = t.customer_id
    GROUP BY c.customer_id
),
ScoredCustomers AS (
    SELECT 
        *,
        ROUND((monetary_spend_6m / 6.0) / credit_limit_inr * 100, 1) AS avg_monthly_util_pct,
        CASE 
            WHEN recency_days <= 20 AND frequency_txns >= 8 AND monetary_spend_6m >= 60000 THEN 'Champions'
            WHEN recency_days <= 45 AND frequency_txns >= 5 THEN 'Loyal Active'
            WHEN recency_days > 90 THEN 'At-Risk / Dormant'
            ELSE 'Regular Spenders'
        END AS rfm_segment
    FROM CustomerActivity
)
SELECT 
    rfm_segment AS Segment,
    COUNT(customer_id) AS Customers,
    ROUND(AVG(recency_days), 1) AS Avg_Recency_Days,
    ROUND(AVG(frequency_txns), 1) AS Avg_Frequency,
    ROUND(AVG(monetary_spend_6m), 2) AS Avg_6M_Spend_INR,
    ROUND(AVG(avg_monthly_util_pct), 1) AS Avg_Utilization_Pct
FROM ScoredCustomers
GROUP BY rfm_segment
ORDER BY Avg_6M_Spend_INR DESC;
"""

# Query B: High-Risk Credit Default Watchlist (High Utilization + Missed Payments)
query_risk = """
WITH Utilization AS (
    SELECT 
        c.customer_id,
        c.city,
        c.card_tier,
        c.credit_limit_inr,
        c.missed_payments_6m,
        ROUND(COALESCE(SUM(t.amount_inr), 0) / 6.0, 2) AS avg_monthly_spend,
        ROUND((COALESCE(SUM(t.amount_inr), 0) / 6.0) / c.credit_limit_inr * 100, 1) AS util_pct
    FROM cardholders c
    LEFT JOIN card_transactions t ON c.customer_id = t.customer_id
    GROUP BY c.customer_id
)
SELECT 
    customer_id,
    city,
    card_tier,
    credit_limit_inr,
    avg_monthly_spend,
    util_pct AS Utilization_Pct,
    missed_payments_6m
FROM Utilization
WHERE missed_payments_6m >= 2 OR util_pct > 75.0
ORDER BY missed_payments_6m DESC, util_pct DESC;
"""

# Query C: Category Spend Share using SQL Window Function
query_category = """
SELECT 
    merchant_category AS Category,
    COUNT(txn_id) AS Total_Txns,
    ROUND(SUM(amount_inr), 2) AS Total_Spend_INR,
    ROUND(SUM(amount_inr) * 100.0 / SUM(SUM(amount_inr)) OVER (), 1) AS Spend_Share_Pct
FROM card_transactions
GROUP BY merchant_category
ORDER BY Total_Spend_INR DESC;
"""

df_rfm = pd.read_sql_query(query_rfm, conn)
df_risk = pd.read_sql_query(query_risk, conn)
df_category = pd.read_sql_query(query_category, conn)
conn.close()

print("=== 1. RFM CUSTOMER SEGMENTATION SUMMARY (SQL CTE) ===")
print(df_rfm.to_string(index=False))
print(f"\n=== 2. CREDIT RISK WATCHLIST ({len(df_risk)} High-Risk Accounts Flagged) ===")
print(df_risk.head(10).to_string(index=False))
print("\n=== 3. SPEND SHARE BY MERCHANT CATEGORY (SQL WINDOW FUNCTION) ===")
print(df_category.to_string(index=False))

# ---------------------------------------------------------
# 4. EXPORT CSV REPORTS & EXECUTIVE CHARTS
# ---------------------------------------------------------
df_rfm.to_csv("rfm_customer_segments.csv", index=False)
df_risk.to_csv("credit_risk_watchlist.csv", index=False)
df_category.to_csv("category_spend_share.csv", index=False)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Chart 1: Average 6-Month Spend by RFM Segment
axes[0].bar(
    df_rfm["Segment"],
    df_rfm["Avg_6M_Spend_INR"],
    color=["#1e8449", "#2874a6", "#d68910", "#b03a2e"],
    edgecolor="black"
)
axes[0].set_title("Average 6-Month Spend (INR) by RFM Segment")
axes[0].set_ylabel("Avg 6-Month Spend (INR)")
axes[0].tick_params(axis="x", rotation=15)

# Chart 2: Spend Share (%) by Merchant Category
axes[1].barh(
    df_category["Category"],
    df_category["Spend_Share_Pct"],
    color="#34495e",
    edgecolor="black"
)
axes[1].invert_yaxis()
axes[1].set_title("Total Card Spend Share (%) by Category")
axes[1].set_xlabel("Share of Total Spend (%)")

plt.tight_layout()
plt.savefig("credit_card_rfm_dashboard.png", dpi=150)
print("\nGenerated SQLite DB, 3 CSV reports, and 'credit_card_rfm_dashboard.png'.")