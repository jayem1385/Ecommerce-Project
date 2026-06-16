"""
question_router.py
------------------
Maps a user's plain-English question to the correct SQL query key
using simple keyword matching.

Test:
    python question_router.py
"""


ROUTES: list[tuple[list[str], str]] = [

    # ── Original 5 routes ─────────────────────────────────────────────────────
    (["category", "costs", "most"],                 "highest_avg_price_category"),
    (["category", "expensive"],                     "highest_avg_price_category"),
    (["category", "price"],                         "highest_avg_price_category"),

    (["user", "order"],                             "largest_orders_by_user"),
    (["user", "cart"],                              "largest_orders_by_user"),
    (["largest", "order"],                          "largest_orders_by_user"),
    (["biggest", "order"],                          "largest_orders_by_user"),

    (["average", "cart"],                           "average_cart_total"),
    (["avg", "cart"],                               "average_cart_total"),
    (["average", "order"],                          "average_cart_total"),

    (["category", "most product"],                  "most_products_by_category"),
    (["category", "most"],                          "most_products_by_category"),
    (["category", "count"],                         "most_products_by_category"),
    (["how many product"],                          "most_products_by_category"),

    # ── Revenue and order anomalies ───────────────────────────────────────────
    (["revenue", "concentration"],                  "revenue_concentration"),
    (["top", "customer", "revenue"],                "revenue_concentration"),
    (["pareto"],                                    "revenue_concentration"),

    (["discount", "abuse"],                         "discount_abuse"),
    (["over", "discount"],                          "discount_abuse"),
    (["discount", "high"],                          "discount_abuse"),

    (["large", "cart", "quantity"],                 "high_quantity_carts"),
    (["abandoned", "cart"],                         "high_quantity_carts"),
    (["high quantity"],                             "high_quantity_carts"),

    # ── Inventory anomalies ── dead stock MUST come before generic stock ──────
    (["dead stock"],                                "dead_stock"),
    (["dead", "stock"],                             "dead_stock"),
    (["never ordered"],                             "dead_stock"),
    (["no sales"],                                  "dead_stock"),

    (["stockout"],                                  "stockout_risk"),
    (["running out"],                               "stockout_risk"),

    (["overstock"],                                 "overstock_by_category"),
    (["category", "inventory", "value"],            "overstock_by_category"),

    # generic stock/inventory routes LAST so they don't swallow dead stock
    (["low stock"],                                 "low_stock_products"),
    (["stock"],                                     "low_stock_products"),
    (["inventory"],                                 "low_stock_products"),

    # ── Product anomalies ─────────────────────────────────────────────────────
    (["rating", "price", "outlier"],                "rating_price_outliers"),
    (["overpriced"],                                "rating_price_outliers"),
    (["underpriced"],                               "rating_price_outliers"),

    (["brand", "performance"],                      "brand_performance_gaps"),
    (["brand", "rating", "spread"],                 "brand_performance_gaps"),

    (["price", "inconsistency"],                    "price_inconsistency"),
    (["price", "variance", "category"],             "price_inconsistency"),

    # ── Customer anomalies ────────────────────────────────────────────────────
    (["high value", "customer"],                    "high_value_customer_concentration"),
    (["top 5", "customer"],                         "high_value_customer_concentration"),
    (["whale", "customer"],                         "high_value_customer_concentration"),
    (["whale"],                                     "high_value_customer_concentration"),

    (["geographic", "spend"],                       "geographic_spend"),
    (["spend", "state"],                            "geographic_spend"),
    (["spend", "city"],                             "geographic_spend"),

    (["age", "spend"],                              "demographic_spend"),
    (["gender", "spend"],                           "demographic_spend"),
    (["demographic"],                               "demographic_spend"),

    # ── Data quality anomalies ────────────────────────────────────────────────
    (["missing", "brand"],                          "missing_brand_category"),
    (["missing", "category"],                       "missing_brand_category"),
    (["null", "brand"],                             "missing_brand_category"),

    (["duplicate", "sku"],                          "duplicate_skus"),
    (["same sku"],                                  "duplicate_skus"),

    (["orphaned", "review"],                        "orphaned_reviews"),
    (["review", "missing", "product"],              "orphaned_reviews"),
]


def route_question(question: str) -> str | None:
    q = question.lower()
    for keywords, query_key in ROUTES:
        if all(kw in q for kw in keywords):
            return query_key
    return None


# ── Test ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_questions = [
        ("Which product category has the highest average price?",     "highest_avg_price_category"),
        ("Which users have placed the largest orders by total value?", "largest_orders_by_user"),
        ("What is the average cart total across all orders?",         "average_cart_total"),
        ("Which products have low stock (under 20 units)?",           "low_stock_products"),
        ("Which category has the most products?",                     "most_products_by_category"),
        ("Are there any orders with discount abuse?",                  "discount_abuse"),
        ("Which products have dead stock?",                            "dead_stock"),
        ("Are there any rating vs price outliers?",                    "rating_price_outliers"),
        ("Which products have missing brand or category?",             "missing_brand_category"),
        ("Are there any duplicate SKUs in the product catalog?",       "duplicate_skus"),
        ("Are there any orphaned reviews without a matching product?", "orphaned_reviews"),
        ("Which customers are whales?",                                "high_value_customer_concentration"),
        ("Show me overpriced products",                                "rating_price_outliers"),
        ("Are there any null brands?",                                 "missing_brand_category"),
        ("What is the geographic spend by state?",                     "geographic_spend"),
        ("What is the revenue concentration?",                         "revenue_concentration"),
        ("What is the weather today?",                                 None),
    ]

    print(f"{'Question':<55} {'Expected':<35} {'Got':<35} {'OK'}")
    print("-" * 135)
    all_pass = True
    for question, expected in test_questions:
        result = route_question(question)
        ok     = "✓" if result == expected else "✗"
        if result != expected:
            all_pass = False
        print(f"{question:<55} {str(expected):<35} {str(result):<35} {ok}")

    print()
    print("All tests passed ✓" if all_pass else "Some tests FAILED ✗")