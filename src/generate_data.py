"""Generate a SYNTHETIC e-commerce orders dataset (clearly not real data).

Usage:  python src/generate_data.py --rows 20000 --out data/raw/orders.csv
The data deliberately contains messy values (missing cities, duplicate rows,
inconsistent text casing, bad dates) so the ETL step has real cleaning to do.
"""
import argparse
import os
import numpy as np
import pandas as pd

CITIES = {"Mumbai": 0.18, "Delhi": 0.17, "Bengaluru": 0.16, "Hyderabad": 0.11,
          "Chennai": 0.10, "Pune": 0.09, "Kolkata": 0.09, "Guwahati": 0.04,
          "Jaipur": 0.06}
CATEGORIES = {"Electronics": (1500, 60000), "Fashion": (300, 5000),
              "Home & Kitchen": (200, 15000), "Books": (100, 1200),
              "Beauty": (150, 3000), "Sports": (300, 9000)}
PAYMENTS = ["UPI", "Credit Card", "Debit Card", "Cash on Delivery", "Net Banking"]


def generate(rows: int, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_customers = max(rows // 4, 100)
    dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
        rng.integers(0, 730, rows), unit="D")
    # mild seasonality: more orders in Oct-Nov (festive season)
    keep = rng.random(rows) < np.where(dates.month.isin([10, 11]), 1.0, 0.75)
    dates = dates[keep]
    rows = len(dates)

    cats = rng.choice(list(CATEGORIES), rows, p=[.22, .25, .2, .1, .13, .1])
    price = np.array([rng.uniform(*CATEGORIES[c]) for c in cats]).round(2)
    qty = rng.choice([1, 1, 1, 2, 2, 3, 4], rows)
    discount = rng.choice([0, 0, 5, 10, 15, 20, 30], rows)
    status = rng.choice(["Delivered", "Returned", "Cancelled"], rows,
                        p=[.86, .09, .05])

    df = pd.DataFrame({
        "order_id": np.arange(100000, 100000 + rows),
        "customer_id": ["C" + str(i).zfill(5) for i in
                        rng.integers(1, n_customers, rows)],
        "order_date": dates.strftime("%Y-%m-%d"),
        "city": rng.choice(list(CITIES), rows, p=list(CITIES.values())),
        "category": cats,
        "unit_price": price,
        "quantity": qty,
        "discount_pct": discount,
        "payment_method": rng.choice(PAYMENTS, rows, p=[.42, .18, .15, .15, .10]),
        "order_status": status,
    })

    # --- inject realistic mess ---
    upper = rng.choice(df.index, int(rows * .02), replace=False)
    df.loc[upper, "city"] = df.loc[upper, "city"].str.upper()
    df.loc[rng.choice(df.index, int(rows * .03), replace=False), "city"] = None
    df.loc[rng.choice(df.index, int(rows * .02), replace=False), "unit_price"] = np.nan
    df.loc[rng.choice(df.index, 25, replace=False), "order_date"] = "not-a-date"
    df = pd.concat([df, df.sample(int(rows * .01), random_state=seed)])  # duplicates
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=20000)
    ap.add_argument("--out", default="data/raw/orders.csv")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    out = generate(a.rows)
    out.to_csv(a.out, index=False)
    print(f"Wrote {len(out):,} rows to {a.out}")
