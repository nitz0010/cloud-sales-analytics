"""Create static PNG charts from the processed tables (used in the README).

Usage: python -m src.make_charts            (after running the ETL)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

P, D = "data/processed", "docs"
os.makedirs(D, exist_ok=True)
orders = pd.read_csv(f"{P}/orders_clean.csv")
kpis = pd.read_csv(f"{P}/monthly_kpis.csv")
seg = pd.read_csv(f"{P}/customer_segments.csv")

fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(kpis["year_month"], kpis["revenue"] / 1e6, marker="o", color="#1F4E9E")
ax.set_title("Monthly realised revenue (INR millions)")
ax.set_ylabel("INR millions")
plt.xticks(rotation=60, fontsize=8)
ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{D}/monthly_revenue.png", dpi=130); plt.close(fig)

cat = orders.groupby("category")["realised_revenue"].sum().sort_values() / 1e6
fig, ax = plt.subplots(figsize=(7, 3.8))
cat.plot.barh(ax=ax, color="#1F4E9E")
ax.set_title("Realised revenue by category (INR millions)")
fig.tight_layout(); fig.savefig(f"{D}/revenue_by_category.png", dpi=130); plt.close(fig)

heat = orders.pivot_table(index="city", columns="category",
                          values="realised_revenue", aggfunc="sum", fill_value=0) / 1e6
fig, ax = plt.subplots(figsize=(8, 4.5))
im = ax.imshow(heat.values, aspect="auto", cmap="Blues")
ax.set_xticks(range(len(heat.columns)), heat.columns, rotation=30, ha="right", fontsize=8)
ax.set_yticks(range(len(heat.index)), heat.index, fontsize=8)
ax.set_title("Revenue heatmap: city x category (INR millions)")
fig.colorbar(im); fig.tight_layout()
fig.savefig(f"{D}/city_category_heatmap.png", dpi=130); plt.close(fig)

order = ["Champions", "Loyal", "Needs Attention", "At Risk"]
counts = seg["segment"].value_counts().reindex(order)
fig, ax = plt.subplots(figsize=(6.5, 3.8))
counts.plot.bar(ax=ax, color="#1F4E9E", rot=0)
ax.set_title("Customer segments (RFM)")
fig.tight_layout(); fig.savefig(f"{D}/customer_segments.png", dpi=130); plt.close(fig)
print("Charts saved in docs/")
