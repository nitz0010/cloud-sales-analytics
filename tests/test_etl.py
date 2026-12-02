import pandas as pd
from src import etl
from src.generate_data import generate


def test_clean_removes_duplicates_and_bad_dates():
    cleaned = etl.clean(generate(2000))
    assert cleaned["order_id"].is_unique
    assert cleaned["order_date"].notna().all()
    assert cleaned["unit_price"].notna().all()
    assert cleaned["city"].notna().all()


def test_revenue_math():
    df = pd.DataFrame({
        "order_id": [1], "customer_id": ["C1"], "order_date": ["2024-01-05"],
        "city": ["pune"], "category": ["Books"], "unit_price": [200.0],
        "quantity": [2], "discount_pct": [10], "payment_method": ["UPI"],
        "order_status": ["Delivered"]})
    out = etl.add_metrics(etl.clean(df))
    assert out.loc[0, "revenue"] == 360.0
    assert out.loc[0, "city"] == "Pune"


def test_returned_orders_have_no_realised_revenue():
    out = etl.add_metrics(etl.clean(generate(2000)))
    assert (out.loc[out["order_status"] != "Delivered", "realised_revenue"] == 0).all()


def test_rfm_has_all_customers_segmented():
    out = etl.add_metrics(etl.clean(generate(5000)))
    assert etl.rfm_segments(out)["segment"].notna().all()
