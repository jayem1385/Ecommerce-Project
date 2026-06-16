"""
db_reader.py
------------
Handles all database connectivity and query execution.
Returns results as a list of dicts (easy to pass to the LLM).

Test:
    python db_reader.py
"""

import pyodbc
from dotenv import load_dotenv
import os

load_dotenv()

DB_SERVER = os.getenv("DB_SERVER")
DB_NAME   = os.getenv("DB_NAME")

# ── All pre-written SQL queries ───────────────────────────────────────────────
QUERIES = {

    # ── Original 5 queries ────────────────────────────────────────────────────
    "highest_avg_price_category": """
        SELECT
            category,
            ROUND(AVG(price), 2) AS avg_price,
            COUNT(*)             AS product_count
        FROM products
        GROUP BY category
        ORDER BY avg_price DESC;
    """,

    "largest_orders_by_user": """
        SELECT TOP 10
            u.firstName,
            u.lastName,
            u.email,
            u.addr_city,
            u.addr_state,
            ROUND(c.total, 2)            AS cart_total,
            ROUND(c.discountedTotal, 2)  AS discounted_total,
            c.totalQuantity              AS items
        FROM carts c
        JOIN users u ON u.id = c.userId
        ORDER BY c.total DESC;
    """,

    "average_cart_total": """
        SELECT
            ROUND(AVG(total), 2)           AS avg_cart_total,
            ROUND(AVG(discountedTotal), 2) AS avg_discounted_total,
            COUNT(*)                       AS total_carts
        FROM carts;
    """,

    "low_stock_products": """
        SELECT
            title,
            category,
            brand,
            stock,
            price,
            rating
        FROM products
        WHERE stock < 20
        ORDER BY stock ASC;
    """,

    "most_products_by_category": """
        SELECT
            category,
            COUNT(*)             AS product_count,
            ROUND(MIN(price), 2) AS min_price,
            ROUND(MAX(price), 2) AS max_price
        FROM products
        GROUP BY category
        ORDER BY product_count DESC;
    """,

    # ── 16 Anomaly detection queries ──────────────────────────────────────────
    "revenue_concentration": """
        SELECT TOP 10
            u.firstName, u.lastName, u.email,
            ROUND(SUM(c.total), 2) AS total_spend,
            ROUND(SUM(c.total) * 100.0 / (SELECT SUM(total) FROM carts), 2) AS pct_of_revenue
        FROM carts c
        JOIN users u ON u.id = c.userId
        GROUP BY u.id, u.firstName, u.lastName, u.email
        ORDER BY total_spend DESC;
    """,

    "discount_abuse": """
        SELECT TOP 20
            c.id AS cart_id,
            u.firstName, u.lastName, u.email,
            ROUND(c.total, 2) AS original_total,
            ROUND(c.discountedTotal, 2) AS discounted_total,
            ROUND((c.total - c.discountedTotal) * 100.0 / c.total, 1) AS discount_pct
        FROM carts c
        JOIN users u ON u.id = c.userId
        WHERE c.total > 0
            AND (c.total - c.discountedTotal) * 100.0 / c.total > 50
        ORDER BY discount_pct DESC;
    """,

    "high_quantity_carts": """
        SELECT
            c.id AS cart_id,
            u.firstName, u.lastName,
            c.totalQuantity AS item_count,
            c.totalProducts AS product_types,
            ROUND(c.total, 2) AS cart_value
        FROM carts c
        JOIN users u ON u.id = c.userId
        WHERE c.totalQuantity > 15
        ORDER BY c.totalQuantity DESC;
    """,

    "dead_stock": """
        SELECT
            p.id, p.title, p.category, p.brand,
            p.stock, p.price,
            ROUND(p.stock * p.price, 2) AS inventory_value
        FROM products p
        WHERE p.stock > 50
            AND p.id NOT IN (SELECT DISTINCT product_id FROM cart_items)
        ORDER BY inventory_value DESC;
    """,

    "stockout_risk": """
        SELECT
            p.id, p.title, p.category, p.brand,
            p.stock AS units_remaining,
            COUNT(ci.item_id) AS times_ordered,
            SUM(ci.quantity) AS total_units_sold
        FROM products p
        JOIN cart_items ci ON ci.product_id = p.id
        WHERE p.stock < 10
        GROUP BY p.id, p.title, p.category, p.brand, p.stock
        ORDER BY times_ordered DESC;
    """,

    "overstock_by_category": """
        SELECT
            p.category,
            SUM(p.stock) AS total_units_in_stock,
            ROUND(SUM(p.stock * p.price), 2) AS total_inventory_value,
            COUNT(DISTINCT ci.cart_id) AS carts_containing_category
        FROM products p
        LEFT JOIN cart_items ci ON ci.product_id = p.id
        GROUP BY p.category
        ORDER BY total_inventory_value DESC;
    """,

    "rating_price_outliers": """
        SELECT
            id, title, category, brand, price, rating,
            CASE
                WHEN rating >= 4.5 AND price < 50  THEN 'Underpriced - high quality low cost'
                WHEN rating <= 2.5 AND price > 200 THEN 'Overpriced - low quality high cost'
                ELSE 'Review manually'
            END AS flag
        FROM products
        WHERE (rating >= 4.5 AND price < 50)
           OR (rating <= 2.5 AND price > 200)
        ORDER BY rating DESC;
    """,

    "brand_performance_gaps": """
        SELECT
            brand,
            COUNT(*) AS product_count,
            ROUND(MAX(rating), 2) AS best_rating,
            ROUND(MIN(rating), 2) AS worst_rating,
            ROUND(MAX(rating) - MIN(rating), 2) AS rating_spread
        FROM products
        WHERE brand IS NOT NULL
        GROUP BY brand
        HAVING COUNT(*) > 1
        ORDER BY rating_spread DESC;
    """,

    "price_inconsistency": """
        SELECT
            category,
            COUNT(*) AS product_count,
            ROUND(MIN(price), 2) AS min_price,
            ROUND(MAX(price), 2) AS max_price,
            ROUND(AVG(price), 2) AS avg_price,
            ROUND(MAX(price) / NULLIF(MIN(price), 0), 1) AS price_ratio
        FROM products
        WHERE category IS NOT NULL
        GROUP BY category
        HAVING COUNT(*) > 1
        ORDER BY price_ratio DESC;
    """,

    "high_value_customer_concentration": """
        SELECT TOP 5
            u.firstName, u.lastName, u.email,
            u.addr_state,
            ROUND(SUM(c.total), 2) AS total_spend,
            ROUND(SUM(c.total) * 100.0 / (SELECT SUM(total) FROM carts), 2) AS pct_of_all_revenue
        FROM carts c
        JOIN users u ON u.id = c.userId
        GROUP BY u.id, u.firstName, u.lastName, u.email, u.addr_state
        ORDER BY total_spend DESC;
    """,

    "geographic_spend": """
        SELECT
            u.addr_state,
            u.addr_city,
            COUNT(DISTINCT c.id) AS cart_count,
            ROUND(AVG(c.total), 2) AS avg_cart_total,
            ROUND(SUM(c.total), 2) AS total_revenue
        FROM carts c
        JOIN users u ON u.id = c.userId
        GROUP BY u.addr_state, u.addr_city
        ORDER BY avg_cart_total DESC;
    """,

    "demographic_spend": """
        SELECT
            u.gender,
            CASE
                WHEN u.age < 25              THEN 'Under 25'
                WHEN u.age BETWEEN 25 AND 34 THEN '25-34'
                WHEN u.age BETWEEN 35 AND 44 THEN '35-44'
                WHEN u.age BETWEEN 45 AND 54 THEN '45-54'
                ELSE '55+'
            END AS age_group,
            COUNT(DISTINCT c.id) AS cart_count,
            ROUND(AVG(c.total), 2) AS avg_cart_total,
            ROUND(SUM(c.total), 2) AS total_spend
        FROM carts c
        JOIN users u ON u.id = c.userId
        GROUP BY u.gender,
            CASE
                WHEN u.age < 25              THEN 'Under 25'
                WHEN u.age BETWEEN 25 AND 34 THEN '25-34'
                WHEN u.age BETWEEN 35 AND 44 THEN '35-44'
                WHEN u.age BETWEEN 45 AND 54 THEN '45-54'
                ELSE '55+'
            END
        ORDER BY avg_cart_total DESC;
    """,

    "missing_brand_category": """
        SELECT
            id, title, price, stock,
            CASE WHEN brand IS NULL    THEN 'Missing brand'    ELSE brand    END AS brand_status,
            CASE WHEN category IS NULL THEN 'Missing category' ELSE category END AS category_status
        FROM products
        WHERE brand IS NULL OR category IS NULL
        ORDER BY price DESC;
    """,

    "duplicate_skus": """
        SELECT
            sku,
            COUNT(*) AS occurrences,
            STRING_AGG(CAST(id AS NVARCHAR), ', ') AS product_ids,
            STRING_AGG(title, ' | ') AS product_titles
        FROM products
        WHERE sku IS NOT NULL
        GROUP BY sku
        HAVING COUNT(*) > 1
        ORDER BY occurrences DESC;
    """,

    "orphaned_reviews": """
        SELECT
            pr.review_id,
            pr.product_id,
            pr.reviewer_name,
            pr.reviewer_email,
            pr.rating,
            pr.comment
        FROM product_reviews pr
        WHERE pr.product_id NOT IN (SELECT id FROM products)
        ORDER BY pr.product_id;
    """,
}


def get_db_connection() -> pyodbc.Connection:
    """Open and return a pyodbc connection using Windows Authentication."""
    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    try:
        return pyodbc.connect(conn_str, timeout=10)
    except pyodbc.Error as e:
        raise ConnectionError(f"Database connection failed: {e}") from e


def run_query(query_key: str) -> list[dict]:
    """
    Execute the query mapped to query_key.
    Returns a list of row dicts.
    Raises ValueError for unknown keys, RuntimeError on SQL failure.
    """
    sql = QUERIES.get(query_key)
    if not sql:
        raise ValueError(f"Unknown query key: '{query_key}'. "
                         f"Available: {list(QUERIES.keys())}")

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    except pyodbc.Error as e:
        raise RuntimeError(f"Query '{query_key}' failed: {e}") from e
    finally:
        conn.close()


# ── Test ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Testing db_reader.py with: highest_avg_price_category\n")
    try:
        rows = run_query("highest_avg_price_category")
        if rows:
            headers = list(rows[0].keys())
            print(" | ".join(headers))
            print("-" * 60)
            for row in rows:
                print(" | ".join(str(row[h]) for h in headers))
        else:
            print("No rows returned.")
    except (ConnectionError, RuntimeError, ValueError) as e:
        print(f"ERROR: {e}")