"""Streamlit dashboard over the processed tables.

Local:   streamlit run src/app.py
On AWS:  DATA_PATH=s3://YOUR-BUCKET/processed streamlit run src/app.py
         (the EC2 instance needs an IAM role with read access to the bucket)
"""
import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import storage  # noqa: E402

DATA_PATH = os.environ.get("DATA_PATH", "data/processed").rstrip("/")

st.set_page_config(page_title="Sales Analytics", layout="wide")
st.title("E-commerce Sales Analytics")
st.caption("Pipeline: S3 -> Lambda (Python ETL) -> S3 -> Athena / Streamlit. "
           "Data is synthetic and generated for demonstration.")


@st.cache_data(ttl=600)
def load(name: str) -> pd.DataFrame:
    return storage.read_csv(f"{DATA_PATH}/{name}")


try:
    orders = load("orders_clean.csv")
    segments = load("customer_segments.csv")
except Exception as exc:  # friendly message instead of a stack trace
    st.error(f"Could not load data from `{DATA_PATH}`. Run the ETL first.\n\n{exc}")
    st.stop()

orders["order_date"] = pd.to_datetime(orders["order_date"])

# ------------------------------------------------------------- sidebar
st.sidebar.header("Filters")
d_min, d_max = orders["order_date"].min().date(), orders["order_date"].max().date()
date_range = st.sidebar.date_input("Order date", (d_min, d_max), d_min, d_max)
cities = st.sidebar.multiselect("City", sorted(orders["city"].unique()))
cats = st.sidebar.multiselect("Category", sorted(orders["category"].unique()))

f = orders
if len(date_range) == 2:
    f = f[(f["order_date"].dt.date >= date_range[0]) & (f["order_date"].dt.date <= date_range[1])]
if cities:
    f = f[f["city"].isin(cities)]
if cats:
    f = f[f["category"].isin(cats)]

if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ----------------------------------------------------------------- KPIs
delivered = f[f["order_status"] == "Delivered"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Realised revenue", f"₹{f['realised_revenue'].sum():,.0f}")
c2.metric("Orders", f"{len(f):,}")
c3.metric("Avg order value", f"₹{delivered['revenue'].mean():,.0f}")
c4.metric("Return rate", f"{(f['order_status'] == 'Returned').mean() * 100:.1f}%")

# --------------------------------------------------------------- charts
tab1, tab2, tab3 = st.tabs(["Trends", "Where & what", "Customers"])

with tab1:
    monthly = f.groupby("year_month", as_index=False)["realised_revenue"].sum()
    st.plotly_chart(px.line(monthly, x="year_month", y="realised_revenue", markers=True,
                            title="Monthly realised revenue"), use_container_width=True)
    pay = f["payment_method"].value_counts().reset_index()
    pay.columns = ["payment_method", "orders"]
    st.plotly_chart(px.pie(pay, names="payment_method", values="orders",
                           title="Payment method mix"), use_container_width=True)

with tab2:
    heat = f.pivot_table(index="city", columns="category",
                         values="realised_revenue", aggfunc="sum", fill_value=0)
    st.plotly_chart(px.imshow(heat, aspect="auto", title="Revenue heatmap: city x category"),
                    use_container_width=True)
    ret = (f.assign(returned=f["order_status"].eq("Returned"))
             .groupby("category", as_index=False)["returned"].mean())
    ret["returned"] *= 100
    st.plotly_chart(px.bar(ret, x="category", y="returned",
                           title="Return rate % by category"), use_container_width=True)

with tab3:
    seg = segments["segment"].value_counts().reset_index()
    seg.columns = ["segment", "customers"]
    st.plotly_chart(px.bar(seg, x="segment", y="customers",
                           title="Customer segments (RFM)"), use_container_width=True)
    st.subheader("Top 10 customers by value")
    st.dataframe(segments.sort_values("monetary", ascending=False).head(10),
                 use_container_width=True)
