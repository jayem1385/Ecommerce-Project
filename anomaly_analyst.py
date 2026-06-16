"""
anomaly_analyst.py
------------------
Anomaly detection analyst. Presents a 15-item menu of business risk
and data quality checks. Each selection runs a SQL query and returns
an AI-generated plain-English finding.

Usage:
    python anomaly_analyst.py
"""

import sys
from db_reader       import run_query
from llm_connector   import ask_llm

# ── Custom system prompt for anomaly analysis ─────────────────────────────────
ANOMALY_SYSTEM_PROMPT = """You are an ecommerce anomaly detection analyst.
Your job is to identify business risks, data quality issues, and unusual patterns.
When reviewing data:
- Flag anything that looks suspicious or unusual
- Be specific — name actual products, customers, or values from the data
- Explain WHY each finding is a problem for the business
- Keep your answer concise but actionable
Use ONLY the data provided. Do not invent or assume additional context."""

# ── Menu of anomaly questions ─────────────────────────────────────────────────
MENU = [
    ("Revenue concentration — who drives the most revenue?",          "revenue_concentration"),
    ("Discount abuse — orders with unusually high discounts",          "discount_abuse"),
    ("High quantity carts — possible bulk buyers or abandoned carts",  "high_quantity_carts"),
    ("Dead stock — products with high inventory never ordered",        "dead_stock"),
    ("Stockout risk — popular products almost out of stock",           "stockout_risk"),
    ("Overstock by category — inventory value vs sales activity",      "overstock_by_category"),
    ("Rating vs price outliers — underpriced or overpriced products",  "rating_price_outliers"),
    ("Brand performance gaps — brands with inconsistent ratings",      "brand_performance_gaps"),
    ("Price inconsistency — extreme price variation within categories","price_inconsistency"),
    ("High value customer concentration — top 5 customers by spend",   "high_value_customer_concentration"),
    ("Geographic spend — which states and cities spend the most",      "geographic_spend"),
    ("Demographic spend — age and gender vs average cart value",       "demographic_spend"),
    ("Missing brand or category — incomplete product records",         "missing_brand_category"),
    ("Duplicate SKUs — same SKU on multiple products",                 "duplicate_skus"),
    ("Orphaned reviews — reviews with no matching product",            "orphaned_reviews"),
]


def print_menu():
    print("\n=== Ecommerce Anomaly Analyst ===\n")
    for i, (label, _) in enumerate(MENU, 1):
        print(f"  {i:>2}. {label}")
    print("   0. Quit\n")


def run_selection(number: int):
    label, query_key = MENU[number - 1]
    print(f"\n[{number}] {label}")
    print("-" * 60)

    try:
        rows = run_query(query_key)
    except (ConnectionError, RuntimeError, ValueError) as e:
        print(f"[DB ERROR] {e}")
        return

    if not rows:
        print("No results returned — no anomalies detected for this check.")
        return

    try:
        answer = ask_llm(label, rows, system_prompt=ANOMALY_SYSTEM_PROMPT)
        print(f"\n{answer}\n")
    except RuntimeError as e:
        print(f"[LLM ERROR] {e}")


def run_interactive():
    while True:
        print_menu()
        try:
            raw = input("Select a number (or type a question): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not raw:
            continue

        if raw.lower() in {"0", "quit", "exit", "q"}:
            print("Goodbye!")
            break

        # Numeric selection
        if raw.isdigit():
            number = int(raw)
            if 1 <= number <= len(MENU):
                run_selection(number)
            else:
                print(f"Please enter a number between 1 and {len(MENU)}.")
            continue

        # Plain-English question fallback
        from question_router import route_question
        query_key = route_question(raw)
        if not query_key:
            print("Sorry, I don't have a query for that question. "
                  "Try rephrasing or pick a number from the menu.")
            continue

        try:
            rows   = run_query(query_key)
            answer = ask_llm(raw, rows, system_prompt=ANOMALY_SYSTEM_PROMPT)
            print(f"\n{answer}\n")
        except (ConnectionError, RuntimeError, ValueError) as e:
            print(f"[ERROR] {e}")


if __name__ == "__main__":
    run_interactive()