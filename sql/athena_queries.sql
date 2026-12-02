-- Run these in Amazon Athena after the ETL has written s3://<bucket>/processed/
-- 1) Create a database and an external table over the cleaned orders
CREATE DATABASE IF NOT EXISTS sales_analytics;

CREATE EXTERNAL TABLE IF NOT EXISTS sales_analytics.orders_clean (
  order_id bigint, customer_id string, order_date string, city string,
  category string, unit_price double, quantity int, discount_pct int,
  payment_method string, order_status string, gross_amount double,
  revenue double, realised_revenue double, year_month string
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
LOCATION 's3://YOUR-BUCKET/athena/orders_clean/'   -- copy orders_clean.csv into this folder
TBLPROPERTIES ('skip.header.line.count'='1');

-- 2) Top 5 cities by realised revenue
SELECT city, ROUND(SUM(realised_revenue),0) AS revenue
FROM sales_analytics.orders_clean
GROUP BY city ORDER BY revenue DESC LIMIT 5;

-- 3) Month-over-month revenue growth (window function)
WITH m AS (
  SELECT year_month, SUM(realised_revenue) AS revenue
  FROM sales_analytics.orders_clean GROUP BY year_month
)
SELECT year_month, ROUND(revenue,0) AS revenue,
       ROUND(100.0*(revenue - LAG(revenue) OVER (ORDER BY year_month))
             / LAG(revenue) OVER (ORDER BY year_month), 2) AS mom_pct
FROM m ORDER BY year_month;

-- 4) Return rate by category
SELECT category,
       ROUND(100.0*AVG(CASE WHEN order_status='Returned' THEN 1 ELSE 0 END),2) AS return_rate_pct
FROM sales_analytics.orders_clean
GROUP BY category ORDER BY return_rate_pct DESC;

-- 5) Rank categories inside each city
SELECT city, category, revenue,
       RANK() OVER (PARTITION BY city ORDER BY revenue DESC) AS rnk
FROM (SELECT city, category, SUM(realised_revenue) AS revenue
      FROM sales_analytics.orders_clean GROUP BY city, category)
ORDER BY city, rnk;

-- 6) Does heavier discounting actually raise order value?
SELECT discount_pct, COUNT(*) AS orders, ROUND(AVG(revenue),0) AS avg_order_value
FROM sales_analytics.orders_clean GROUP BY discount_pct ORDER BY discount_pct;
