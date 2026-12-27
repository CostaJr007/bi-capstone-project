"""
run_predictive_pipeline.py
--------------------------
Generates the 4 PII-free predictive Gold outputs aligned to `bi_analytics.pred_*`:
  1. pred_sales_forecast.csv      (Monthly MA-3m baseline + 3-month forecast + 95% PI)
  2. pred_customer_segments.csv   (RFM + K-Means k=3 + exp inactivity prob + EB CLV)
  3. pred_discount_breakeven.csv  (Deterministic break-even lift matrix by category)
  4. pred_anomaly_flags.csv       (3-layer anomalies: rules, daily IQR, IsolationForest)

Inputs : data/raw/retail_sales_dataset.xlsx (4 sheets)
Outputs: data/gold_ml/*.csv (ready to load into BigQuery `bi_analytics.pred_*`)
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
import numpy as np
import pandas as pd

try:
    from sklearn.cluster import KMeans
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_XLSX = os.path.join(BASE_DIR, "data", "raw", "retail_sales_dataset.xlsx")
OUT_DIR = os.path.join(BASE_DIR, "data", "gold_ml")
REF_DATE = pd.Timestamp("2025-09-09")


def load_and_prepare() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    customers = pd.read_excel(RAW_XLSX, sheet_name="Customers")
    products = pd.read_excel(RAW_XLSX, sheet_name="Products")
    stores = pd.read_excel(RAW_XLSX, sheet_name="Stores")
    transactions = pd.read_excel(RAW_XLSX, sheet_name="Transactions")

    customers["BirthDate"] = pd.to_datetime(customers["BirthDate"])
    customers["JoinDate"] = pd.to_datetime(customers["JoinDate"])
    transactions["Date"] = pd.to_datetime(transactions["Date"])

    customers["customer_age"] = (
        REF_DATE.year - customers["BirthDate"].dt.year
        - ((REF_DATE.month < customers["BirthDate"].dt.month) |
           ((REF_DATE.month == customers["BirthDate"].dt.month) & (REF_DATE.day < customers["BirthDate"].dt.day))).astype(int)
    )
    customers["age_band"] = pd.cut(
        customers["customer_age"],
        bins=[0, 24, 34, 44, 54, 64, 120],
        labels=["18-24", "25-34", "35-44", "45-54", "55-64", "65+"],
    ).astype(str)

    df = (
        transactions
        .merge(products, on="ProductID", how="left")
        .merge(customers, on="CustomerID", how="left")
        .merge(stores, on="StoreID", how="left")
    )
    df["total_sales"] = df["Quantity"] * df["UnitPrice"] * (1 - df["Discount"])
    df["total_cost"] = df["Quantity"] * df["CostPrice"]
    df["profit"] = df["total_sales"] - df["total_cost"]
    df["is_pre_join_purchase"] = df["Date"] < df["JoinDate"]
    df["is_negative_profit"] = df["profit"] < 0
    return customers, products, stores, transactions, df


def build_sales_forecast(df: pd.DataFrame, gen_ts: str) -> pd.DataFrame:
    df_m = df.copy()
    df_m["period_month"] = df_m["Date"].dt.to_period("M").dt.to_timestamp()
    monthly = df_m.groupby("period_month", as_index=False)["total_sales"].sum().sort_values("period_month")

    # Exclude partial boundary months (2023-09 and 2025-09) from training/WAPE
    full_months = monthly[(monthly["period_month"] > "2023-09-01") & (monthly["period_month"] < "2025-09-01")].copy()
    full_months["ma3_pred"] = full_months["total_sales"].shift(1).rolling(3).mean()

    eval_df = full_months.dropna(subset=["ma3_pred"])
    residuals = eval_df["total_sales"] - eval_df["ma3_pred"]
    sigma = float(residuals.std(ddof=1))
    wape = float(residuals.abs().sum() / eval_df["total_sales"].sum() * 100.0)

    hist = pd.DataFrame({
        "period_month": full_months["period_month"].dt.strftime("%Y-%m-%d"),
        "granularity": "monthly",
        "model_name": "MA-3m_baseline",
        "actual_revenue": full_months["total_sales"].round(2),
        "forecast_revenue": full_months["ma3_pred"].round(2),
        "ci95_lower": (full_months["ma3_pred"] - 1.96 * sigma).round(2),
        "ci95_upper": (full_months["ma3_pred"] + 1.96 * sigma).round(2),
        "wape_pct": round(wape, 2),
        "is_forecast": False,
        "generated_at": gen_ts,
    })

    # Recursive 3-month ahead forecast starting from 2025-09-01
    last_values = full_months["total_sales"].tail(3).tolist()
    future_rows = []
    start_month = pd.Timestamp("2025-09-01")
    for h in range(1, 4):
        pred = float(np.mean(last_values[-3:]))
        future_month = start_month + pd.DateOffset(months=h - 1)
        future_rows.append({
            "period_month": future_month.strftime("%Y-%m-%d"),
            "granularity": "monthly",
            "model_name": "MA-3m_baseline",
            "actual_revenue": np.nan,
            "forecast_revenue": round(pred, 2),
            "ci95_lower": round(pred - 1.96 * sigma, 2),
            "ci95_upper": round(pred + 1.96 * sigma, 2),
            "wape_pct": round(wape, 2),
            "is_forecast": True,
            "generated_at": gen_ts,
        })
        last_values.append(pred)

    return pd.concat([hist, pd.DataFrame(future_rows)], ignore_index=True)


def build_customer_segments(customers: pd.DataFrame, df: pd.DataFrame, gen_ts: str) -> pd.DataFrame:
    rfm = df.groupby("CustomerID", as_index=False).agg(
        last_purchase=("Date", "max"),
        frequency=("TransactionID", "count"),
        monetary_clv=("total_sales", "sum"),
    )
    rfm["recency_days"] = (REF_DATE - rfm["last_purchase"]).dt.days
    rfm = rfm.merge(customers[["CustomerID", "Gender", "age_band"]], on="CustomerID", how="left")

    # Rule-based RFM quintiles
    r_score = 6 - pd.qcut(rfm["recency_days"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    f_score = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    m_score = pd.qcut(rfm["monetary_clv"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    def label_rfm(r: int, f: int, m: int) -> str:
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        if f >= 4 and m >= 3:
            return "Loyal Customers"
        if r <= 2 and f >= 3:
            return "At Risk"
        if r <= 2 and f <= 2:
            return "Hibernating"
        return "Potential / Core"

    rfm["rfm_segment"] = [label_rfm(r, f, m) for r, f, m in zip(r_score, f_score, m_score)]

    # K-Means (k=3) on scaled RFM
    if HAS_SKLEARN:
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(rfm[["recency_days", "frequency", "monetary_clv"]])
        km = KMeans(n_clusters=3, random_state=42, n_init=20)
        rfm["kmeans_cluster"] = km.fit_predict(X_scaled)
    else:
        rfm["kmeans_cluster"] = -1

    # Exponential inactivity probability & Empirical Bayes shrunk CLV
    mean_gap = 730.0 / rfm["frequency"].mean()
    rfm["inactivity_prob_30d"] = (1.0 - np.exp(-rfm["recency_days"] / mean_gap)).round(4)

    grand_mean_clv = rfm["monetary_clv"].mean()
    rfm["clv_eb_shrunk"] = (0.7 * rfm["monetary_clv"] + 0.3 * grand_mean_clv).round(2)

    return pd.DataFrame({
        "customer_id": rfm["CustomerID"],
        "gender": rfm["Gender"],
        "age_band": rfm["age_band"],
        "recency_days": rfm["recency_days"].astype(int),
        "frequency": rfm["frequency"].astype(int),
        "monetary_clv": rfm["monetary_clv"].round(2),
        "rfm_segment": rfm["rfm_segment"],
        "kmeans_cluster": rfm["kmeans_cluster"].astype(int),
        "inactivity_prob_30d": rfm["inactivity_prob_30d"],
        "clv_eb_shrunk": rfm["clv_eb_shrunk"],
        "generated_at": gen_ts,
    })


def build_discount_breakeven(df: pd.DataFrame, gen_ts: str) -> pd.DataFrame:
    base_margins = (
        df[df["Discount"] == 0.0]
        .groupby("Category", as_index=False)
        .apply(lambda g: pd.Series({"base_margin_pct": float(g["profit"].sum() / g["total_sales"].sum())}), include_groups=False)
    )
    agg = df.groupby(["Category", "Discount"], as_index=False).agg(
        observed_transactions=("TransactionID", "count"),
        avg_profit_per_tx=("profit", "mean"),
        total_sales=("total_sales", "sum"),
        total_profit=("profit", "sum"),
    )
    agg["net_margin_pct"] = agg["total_profit"] / agg["total_sales"]
    agg = agg.merge(base_margins, on="Category", how="left")
    # Break-even volume lift: d / (m0 - d)
    agg["breakeven_lift_pct"] = np.where(
        agg["Discount"] == 0,
        0.0,
        agg["Discount"] / (agg["base_margin_pct"] - agg["Discount"]),
    )

    return pd.DataFrame({
        "category": agg["Category"],
        "discount": agg["Discount"].round(4),
        "base_margin_pct": agg["base_margin_pct"].round(4),
        "net_margin_pct": agg["net_margin_pct"].round(4),
        "breakeven_lift_pct": agg["breakeven_lift_pct"].round(4),
        "avg_profit_per_tx": agg["avg_profit_per_tx"].round(2),
        "observed_transactions": agg["observed_transactions"].astype(int),
        "generated_at": gen_ts,
    })


def build_anomaly_flags(df: pd.DataFrame, gen_ts: str) -> pd.DataFrame:
    daily = df.groupby("Date", as_index=False)["total_sales"].sum()
    q1, q3 = daily["total_sales"].quantile(0.25), daily["total_sales"].quantile(0.75)
    iqr = q3 - q1
    upper_iqr = q3 + 1.5 * iqr
    spike_dates = set(daily[daily["total_sales"] > upper_iqr]["Date"])

    out = df.copy()
    out["is_daily_iqr_spike"] = out["Date"].isin(spike_dates)

    if HAS_SKLEARN:
        feats = out[["Quantity", "Discount", "UnitPrice", "total_sales", "profit"]]
        iso = IsolationForest(contamination=0.02, random_state=42)
        preds = iso.fit_predict(feats)
        scores = iso.decision_function(feats)
        out["is_isoforest_outlier"] = preds == -1
        out["isoforest_score"] = np.round(scores, 4)
    else:
        out["is_isoforest_outlier"] = False
        out["isoforest_score"] = 0.0

    def reason(row: pd.Series) -> str:
        flags = []
        if row["is_pre_join_purchase"]:
            flags.append("pre_join_purchase")
        if row["is_negative_profit"]:
            flags.append("negative_profit")
        if row["is_daily_iqr_spike"]:
            flags.append("daily_iqr_spike")
        if row["is_isoforest_outlier"]:
            flags.append("isoforest_high_ticket")
        return "|".join(flags) if flags else "ok"

    out["anomaly_reason"] = out.apply(reason, axis=1)

    return pd.DataFrame({
        "transaction_id": out["TransactionID"],
        "transaction_date": out["Date"].dt.strftime("%Y-%m-%d"),
        "store_id": out["StoreID"],
        "region": out["Region"],
        "category": out["Category"],
        "total_sales": out["total_sales"].round(2),
        "profit": out["profit"].round(2),
        "is_pre_join_purchase": out["is_pre_join_purchase"].astype(bool),
        "is_negative_profit": out["is_negative_profit"].astype(bool),
        "is_daily_iqr_spike": out["is_daily_iqr_spike"].astype(bool),
        "is_isoforest_outlier": out["is_isoforest_outlier"].astype(bool),
        "isoforest_score": out["isoforest_score"],
        "anomaly_reason": out["anomaly_reason"],
        "generated_at": gen_ts,
    })


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    customers, products, stores, transactions, df = load_and_prepare()

    forecast = build_sales_forecast(df, gen_ts)
    segments = build_customer_segments(customers, df, gen_ts)
    breakeven = build_discount_breakeven(df, gen_ts)
    anomalies = build_anomaly_flags(df, gen_ts)

    outputs = {
        "pred_sales_forecast.csv": forecast,
        "pred_customer_segments.csv": segments,
        "pred_discount_breakeven.csv": breakeven,
        "pred_anomaly_flags.csv": anomalies,
    }
    for fname, table in outputs.items():
        path = os.path.join(OUT_DIR, fname)
        table.to_csv(path, index=False, encoding="utf-8")
        print(f"Saved {fname}: {len(table)} rows -> {path}")

    print(f"HAS_SKLEARN={HAS_SKLEARN}")
    print(f"Forecast WAPE (MA-3m): {forecast['wape_pct'].iloc[0]}%")
    print(f"Anomalies summary: pre_join={int(anomalies['is_pre_join_purchase'].sum())}, "
          f"neg_profit={int(anomalies['is_negative_profit'].sum())}, "
          f"iqr_spike_tx={int(anomalies['is_daily_iqr_spike'].sum())}, "
          f"isoforest={int(anomalies['is_isoforest_outlier'].sum())}")


if __name__ == "__main__":
    main()
