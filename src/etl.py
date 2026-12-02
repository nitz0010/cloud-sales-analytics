"""ETL pipeline: raw orders  ->  clean orders + KPI tables + customer segments.

Run locally:
    python -m src.etl --raw data/raw/orders.csv --out data/processed
Run against S3:
    python -m src.etl --raw s3://my-bucket/raw/orders.csv --out s3://my-bucket/processed
"""
import argparse
import logging
import pandas as pd

from src import storage

log = logging.getLogger("etl")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# ----------------------------------------------------------------- clean
def clean(df: pd.DataFrame) -> pd.DataFrame:
    n0 = len(df)
    df = df.drop_duplicates(subset="order_id").copy()
    log.info("Removed %d duplicate orders", n0 - len(df))

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    bad_dates = int(df["order_date"].isna().sum())
    df = df.dropna(subset=["order_date"])
    log.info("Dropped %d rows with invalid dates", bad_dates)

    df["city"] = df["city"].fillna("Unknown").str.strip().str.title()

    # impute missing prices with the median price of the same category
    df["unit_price"] = df["unit_price"].fillna(
        df.groupby("category")["unit_price"].transform("median"))

    df["quantity"] = df["quantity"].clip(lower=1)
    return df


# ------------------------------------------------------------- transform
def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["gross_amount"] = df["unit_price"] * df["quantity"]
    df["revenue"] = (df["gross_amount"] * (1 - df["discount_pct"] / 100)).round(2)
    # only delivered orders count as realised revenue
    df["realised_revenue"] = df["revenue"].where(df["order_status"] == "Delivered", 0.0)
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
    return df


def monthly_kpis(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("year_month").agg(
        orders=("order_id", "count"),
        customers=("customer_id", "nunique"),
        revenue=("realised_revenue", "sum"),
        return_rate=("order_status", lambda s: (s == "Returned").mean()),
    ).reset_index()
    g["aov"] = (g["revenue"] / g["orders"]).round(2)
    g["revenue_mom_pct"] = (g["revenue"].pct_change() * 100).round(2)
    g["revenue"] = g["revenue"].round(2)
    g["return_rate"] = (g["return_rate"] * 100).round(2)
    return g


def category_city_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["city", "category"])
              .agg(orders=("order_id", "count"),
                   revenue=("realised_revenue", "sum"))
              .round(2).reset_index())


def rfm_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Recency / Frequency / Monetary scoring -> simple customer segments."""
    d = df[df["order_status"] == "Delivered"].copy()
    d["order_date"] = pd.to_datetime(d["order_date"])
    snapshot = d["order_date"].max() + pd.Timedelta(days=1)
    rfm = d.groupby("customer_id").agg(
        recency=("order_date", lambda s: (snapshot - s.max()).days),
        frequency=("order_id", "count"),
        monetary=("realised_revenue", "sum"),
    ).reset_index()

    def score(s, ascending):
        return pd.qcut(s.rank(method="first", ascending=ascending), 4,
                       labels=[1, 2, 3, 4]).astype(int)

    rfm["r"] = score(rfm["recency"], ascending=False)   # recent = high score
    rfm["f"] = score(rfm["frequency"], ascending=True)
    rfm["m"] = score(rfm["monetary"], ascending=True)
    total = rfm["r"] + rfm["f"] + rfm["m"]
    rfm["segment"] = pd.cut(total, [0, 5, 8, 10, 12],
                            labels=["At Risk", "Needs Attention", "Loyal", "Champions"])
    rfm["monetary"] = rfm["monetary"].round(2)
    return rfm


# ------------------------------------------------------------------ run
def run(raw_path: str, out_dir: str) -> dict:
    out_dir = out_dir.rstrip("/")
    raw = storage.read_csv(raw_path)
    log.info("Read %d raw rows from %s", len(raw), raw_path)

    orders = add_metrics(clean(raw))
    outputs = {
        "orders_clean.csv": orders,
        "monthly_kpis.csv": monthly_kpis(orders),
        "city_category_summary.csv": category_city_summary(orders),
        "customer_segments.csv": rfm_segments(orders),
    }
    for name, frame in outputs.items():
        storage.write_csv(frame, f"{out_dir}/{name}")
        log.info("Wrote %-28s %6d rows", name, len(frame))
    return {k: len(v) for k, v in outputs.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/orders.csv")
    ap.add_argument("--out", default="data/processed")
    a = ap.parse_args()
    run(a.raw, a.out)
