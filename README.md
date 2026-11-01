Ecommerce AI Analyst System
A Python ETL pipeline and LLM-powered analyst that turns raw ecommerce API data into a SQL Server star schema, detects 11 categories of business risk with SQL, and answers plain-English questions about the data using Claude or OpenAI.
Stack: Python · pandas · requests · SQL Server · SQLAlchemy / pyodbc · Claude / OpenAI API · python-dotenv
---
What it does
ETL: `pipeline.py` pulls products, users and carts from the DummyJSON REST API, flattens the nested JSON with pandas, and loads it into a SQL Server star schema.
AI analyst: `analyst.py` answers general business questions ("Who are our top customers?") from live database data.
Anomaly analyst: `anomaly_analyst.py` is a second AI persona focused on data quality and business risk, backed by 16 anomaly-detection SQL queries.
Architecture
```
DummyJSON API ──► pipeline.py (ETL) ──► SQL Server (star schema)
                                              │  read-only
                    user question ──► question_router.py ──► db_reader.py (SQL)
                                                                  │
                                              query results as context
                                                                  ▼
                                           analyst.py / anomaly_analyst.py ──► Claude / OpenAI ──► plain-English answer
```
Key design rule: the LLM never touches raw API data. It reads only from the database, after the ETL has loaded and structured the data. That keeps answers grounded in validated data and keeps the AI layer separate from ingestion.
Data model: `carts` fact table, with `users` and `products` dimension tables.
Routing: a keyword router matches each question to a SQL query (for example, "discount", "coupon" and "markdown" all route to the discount-abuse query), runs it, and passes the result rows to the LLM as context. Adding a new anomaly type takes one SQL entry in `db_reader.py` and one keyword pattern in `question_router.py`.
Risks detected
Category	What the query finds
Revenue concentration	Top customers by share of total revenue
Discount abuse	Orders with 50%+ discount rates
High-quantity carts	Carts with 15+ items
Dead stock	High-inventory products never ordered
Stockout risk	Low-stock products still being ordered
Overstock by category	Category inventory vs. actual cart demand
Rating / price outliers	Products priced out of line with their review score
Brand performance gaps	Best vs. worst rated products per brand
Duplicate SKUs	Products sharing the same SKU code
Data quality gaps	NULL brand or category, orphaned reviews
Price consistency	Wide price variance within one category
`seed_data.sql` adds test rows with known anomalies (for example, duplicate SKUs and orphaned reviews) so every query can be verified against expected results.
Project structure
File	Purpose
`pipeline.py`	ETL: DummyJSON API → pandas → SQL Server
`analyst.py`	LLM analyst for general business questions
`anomaly_analyst.py`	LLM analyst for anomaly and data-quality questions
`db_reader.py`	Dictionary of named SQL queries, including 16 anomaly queries
`question_router.py`	Keyword router from question to SQL query
`seed_data.sql`	Test data with planted anomalies
`.env.example`	Template for API keys and DB connection string (real `.env` is git-ignored)
How to run
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure credentials
cp .env.example .env        # then add your DB connection string and API key

# 3. Load the data
python pipeline.py
sqlcmd -S <server> -d EcommerceDB -i seed_data.sql   # optional: planted anomalies

# 4. Ask questions
python analyst.py
python anomaly_analyst.py
```
Example questions
"Which customers account for the most revenue?"
"Are there any carts with suspicious discounts?"
"Which products are at risk of stocking out?"
"Do we have any duplicate SKUs or orphaned reviews?"
Next steps
Schedule the ETL with Airflow or cron
Send Slack or email alerts when a threshold is crossed (for example, discount > 60%)
Add a Power BI dashboard for anomaly trends
Add an orchestrator that routes questions between the two analysts automatically
Acknowledgments
Built by following TeachlyTech's Ecommerce AI Analyst guides.
