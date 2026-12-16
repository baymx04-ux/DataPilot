"""Compute expected answers for evaluation datasets using DuckDB."""

import duckdb
import json

def load(name):
    rel = duckdb.read_csv(f"evaluation/datasets/{name}.csv")
    duckdb.register("df", rel)
    return rel

results = {}

# 1. retail_sales.csv
df = load("retail_sales")
r = {}
r["row_count"] = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
r["sum_sale_amount"] = duckdb.sql("SELECT SUM(sale_amount) FROM df").fetchall()[0][0]
r["avg_sale_amount"] = round(duckdb.sql("SELECT AVG(sale_amount) FROM df").fetchall()[0][0], 2)
r["min_sale_amount"] = duckdb.sql("SELECT MIN(sale_amount) FROM df").fetchall()[0][0]
r["max_sale_amount"] = duckdb.sql("SELECT MAX(sale_amount) FROM df").fetchall()[0][0]
r["sum_by_region"] = [(x[0], x[1]) for x in duckdb.sql("SELECT region, SUM(sale_amount) FROM df GROUP BY region ORDER BY region").fetchall()]
r["top5_products_by_units"] = [(x[0], x[1]) for x in duckdb.sql("SELECT product, SUM(units) FROM df GROUP BY product ORDER BY SUM(units) DESC LIMIT 5").fetchall()]
r["sale_amount_gt_1000_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE sale_amount > 1000").fetchall()[0][0]
r["sum_by_month"] = [(x[0], x[1]) for x in duckdb.sql("SELECT month, SUM(sale_amount) FROM (SELECT CAST(date AS VARCHAR) as d, substr(CAST(date AS VARCHAR),1,7) as month, sale_amount FROM df) GROUP BY month ORDER BY month").fetchall()]
r["null_counts"] = {}
for col in ['date','region','product','units','sale_amount','customer_segment']:
    try:
        r["null_counts"][col] = duckdb.sql(f'SELECT COUNT(*) FROM df WHERE "{col}" IS NULL OR CAST("{col}" AS VARCHAR) = \'\'').fetchall()[0][0]
    except Exception:
        r["null_counts"][col] = duckdb.sql(f'SELECT COUNT(*) FROM df WHERE "{col}" IS NULL').fetchall()[0][0]
total = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
distinct = duckdb.sql("SELECT COUNT(*) FROM (SELECT DISTINCT * FROM df)").fetchall()[0][0]
r["duplicate_rows"] = total - distinct
results["retail_sales"] = r

# 2. employee_records.csv
df = load("employee_records")
r = {}
r["row_count"] = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
r["sum_salary"] = duckdb.sql("SELECT SUM(salary) FROM df").fetchall()[0][0]
r["avg_salary"] = round(duckdb.sql("SELECT AVG(salary) FROM df").fetchall()[0][0], 2)
r["min_salary"] = duckdb.sql("SELECT MIN(salary) FROM df").fetchall()[0][0]
r["max_salary"] = duckdb.sql("SELECT MAX(salary) FROM df").fetchall()[0][0]
r["avg_salary_by_dept"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT department, AVG(salary) FROM df GROUP BY department ORDER BY department").fetchall()]
r["top5_salary"] = [(x[0], x[1]) for x in duckdb.sql("SELECT name, salary FROM df ORDER BY salary DESC LIMIT 5").fetchall()]
r["salary_gt_90000_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE salary > 90000").fetchall()[0][0]
r["active_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE status = 'active'").fetchall()[0][0]
r["avg_rating_by_dept"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT department, AVG(performance_rating) FROM df GROUP BY department ORDER BY department").fetchall()]
total = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
distinct = duckdb.sql("SELECT COUNT(*) FROM (SELECT DISTINCT * FROM df)").fetchall()[0][0]
r["duplicate_rows"] = total - distinct
results["employee_records"] = r

# 3. customer_survey.csv
df = load("customer_survey")
r = {}
r["row_count"] = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
r["avg_satisfaction"] = round(duckdb.sql("SELECT AVG(satisfaction_score) FROM df").fetchall()[0][0], 2)
r["min_satisfaction"] = duckdb.sql("SELECT MIN(satisfaction_score) FROM df").fetchall()[0][0]
r["max_satisfaction"] = duckdb.sql("SELECT MAX(satisfaction_score) FROM df").fetchall()[0][0]
r["would_recommend_yes_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE would_recommend = 'yes'").fetchall()[0][0]
r["would_recommend_no_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE would_recommend = 'no'").fetchall()[0][0]
r["satisfaction_by_age_group"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT age_group, AVG(satisfaction_score) FROM df GROUP BY age_group ORDER BY age_group").fetchall()]
r["satisfaction_by_dept"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT department, AVG(satisfaction_score) FROM df GROUP BY department ORDER BY department").fetchall()]
r["low_satisfaction_le_2_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE satisfaction_score <= 2").fetchall()[0][0]
results["customer_survey"] = r

# 4. product_inventory.csv
df = load("product_inventory")
r = {}
r["row_count"] = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
r["total_stock"] = duckdb.sql("SELECT SUM(stock_quantity) FROM df").fetchall()[0][0]
r["min_stock"] = duckdb.sql("SELECT MIN(stock_quantity) FROM df").fetchall()[0][0]
r["max_stock"] = duckdb.sql("SELECT MAX(stock_quantity) FROM df").fetchall()[0][0]
r["below_reorder_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE stock_quantity <= reorder_level").fetchall()[0][0]
r["inventory_value_by_category"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT category, SUM(stock_quantity * unit_price) FROM df GROUP BY category ORDER BY category").fetchall()]
r["top5_by_stock_value"] = [(x[0], round(x[1],2)) for x in duckdb.sql("SELECT product_name, stock_quantity * unit_price as value FROM df ORDER BY value DESC LIMIT 5").fetchall()]
r["electronics_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE category = 'Electronics'").fetchall()[0][0]
r["office_supplies_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE category = 'Office Supplies'").fetchall()[0][0]
results["product_inventory"] = r

# 5. website_visits.csv
df = load("website_visits")
r = {}
r["row_count"] = duckdb.sql("SELECT COUNT(*) FROM df").fetchall()[0][0]
r["total_visitors"] = duckdb.sql("SELECT SUM(visitors) FROM df").fetchall()[0][0]
r["avg_visitors"] = round(duckdb.sql("SELECT AVG(visitors) FROM df").fetchall()[0][0], 2)
r["max_visitors"] = duckdb.sql("SELECT MAX(visitors) FROM df").fetchall()[0][0]
r["visitors_by_page"] = [(x[0], x[1]) for x in duckdb.sql("SELECT page, SUM(visitors) FROM df GROUP BY page ORDER BY page").fetchall()]
r["visitors_by_source"] = [(x[0], x[1]) for x in duckdb.sql("SELECT traffic_source, SUM(visitors) FROM df GROUP BY traffic_source ORDER BY traffic_source").fetchall()]
r["visitors_gt_1000_count"] = duckdb.sql("SELECT COUNT(*) FROM df WHERE visitors > 1000").fetchall()[0][0]
r["avg_bounce_rate"] = round(duckdb.sql("SELECT AVG(bounce_rate) FROM df").fetchall()[0][0], 3)
r["home_page_visitors"] = duckdb.sql("SELECT SUM(visitors) FROM df WHERE page = 'Home'").fetchall()[0][0]
results["website_visits"] = r

# Print as JSON for reference
print(json.dumps(results, indent=2))
