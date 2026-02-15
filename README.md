# 📊 Mini Data Warehouse — Stock Market Analytics

A local data warehouse built from scratch with a real ETL pipeline, layered architecture (RAW → STAGING → ANALYTICS), and an interactive dashboard.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red?logo=streamlit)

---

## Architecture

```
yfinance API
     │
     ▼
┌──────────┐     ┌──────────────┐     ┌────────────────┐     ┌───────────┐
│  Ingest  │────▶│  RAW Schema  │────▶│ STAGING Schema │────▶│ ANALYTICS │
│ (Python) │     │  (raw data)  │     │ (cleaned data) │     │ (metrics) │
└──────────┘     └──────────────┘     └────────────────┘     └─────┬─────┘
                                                                   │
                                                                   ▼
                                                           ┌──────────────┐
                                                           │  Streamlit   │
                                                           │  Dashboard   │
                                                           └──────────────┘
```

## Data Layers

| Layer | Schema | Purpose |
|-------|--------|---------|
| **RAW** | `raw` | Untouched data from yfinance API + ingestion logs |
| **STAGING** | `staging` | Deduplicated, typed, with daily returns and range |
| **ANALYTICS** | `analytics` | MA(7/20/50), RSI-14, volatility, cumulative returns |

## Metrics Computed

- **Moving Averages**: 7, 20, and 50-day windows
- **RSI (14)**: Relative Strength Index for overbought/oversold signals
- **Volatility**: 20-day rolling standard deviation of returns
- **Cumulative Return**: Total return since start of period
- **Volume MA**: 20-day volume moving average

## Tech Stack

- **Database**: PostgreSQL 15 (Docker)
- **Language**: Python 3.10+
- **ETL**: pandas + SQLAlchemy
- **Data Source**: yfinance (Yahoo Finance API)
- **Dashboard**: Streamlit + Plotly
- **Infrastructure**: Docker Compose

## Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/YOUR_USER/mini-data-warehouse.git
cd mini-data-warehouse

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start Database

```bash
docker-compose up -d
```

### 3. Run Pipeline

```bash
python run_pipeline.py
```

This will:
1. Download 1 year of stock data (NVDA, AAPL, MSFT, GOOGL, AMZN)
2. Load into RAW layer
3. Clean and transform into STAGING
4. Compute analytics metrics

### 4. Launch Dashboard

```bash
streamlit run dashboard/app.py
```

### Custom Stocks

```bash
python -m ingest.ingest_stocks --symbols TSLA META NFLX --period 6mo
python -m transform.staging
python -m transform.analytics
```

## Project Structure

```
mini_dw/
├── ingest/
│   └── ingest_stocks.py      # API ingestion → RAW
├── transform/
│   ├── staging.py             # RAW → STAGING
│   └── analytics.py           # STAGING → ANALYTICS
├── dashboard/
│   └── app.py                 # Streamlit dashboard
├── db/
│   ├── connection.py          # SQLAlchemy engine
│   └── init.sql               # Schema + tables DDL
├── tests/
├── run_pipeline.py            # Full pipeline orchestrator
├── docker-compose.yml
├── requirements.txt
└── .env
```

## Roadmap (Sprint 2)

- [ ] Incremental ingestion (only new data)
- [ ] Airflow/Prefect orchestration
- [ ] dbt for transformations
- [ ] Data quality tests (Great Expectations)
- [ ] Schema versioning (Alembic)
- [ ] Full Docker containerization (app + db)
- [ ] CI/CD pipeline

---

*Built as a portfolio project demonstrating data engineering fundamentals: ETL pipelines, data warehouse layering, SQL modeling, and analytics dashboarding.*
