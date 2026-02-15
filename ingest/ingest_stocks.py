"""
Ingestão de dados de ações via yfinance → camada RAW.

Uso:
    python -m ingest.ingest_stocks
    python -m ingest.ingest_stocks --symbols NVDA AAPL --period 6mo
"""

import argparse
import logging
from datetime import datetime

import pandas as pd
import yfinance as yf
from sqlalchemy import text

from db.connection import get_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

DEFAULT_SYMBOLS = ["NVDA", "AAPL", "MSFT", "GOOGL", "AMZN"]
DEFAULT_PERIOD = "1y"


def ingest_stock(engine, symbol: str, period: str) -> dict:
    """Ingest one stock symbol into raw.stock_prices."""
    logger.info(f"Downloading {symbol} (period={period})...")

    try:
        df = yf.download(symbol, period=period, progress=False)

        if df.empty:
            raise ValueError(f"No data returned for {symbol}")

        # Flatten MultiIndex columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]

        # Padronizar nomes
        rename_map = {
            "adj close": "adj_close",
        }
        df.rename(columns=rename_map, inplace=True)

        # Selecionar colunas relevantes
        cols = ["date", "open", "high", "low", "close", "volume"]
        df = df[[c for c in cols if c in df.columns]]

        df["symbol"] = symbol
        df["ingested_at"] = datetime.utcnow()

        # Converter tipos
        df["date"] = pd.to_datetime(df["date"]).dt.date
        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        if "volume" in df.columns:
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").astype("Int64")

        rows = len(df)
        df.to_sql(
            "stock_prices",
            engine,
            schema="raw",
            if_exists="append",
            index=False,
            method="multi",
        )

        # Log de ingestão
        log_entry = {
            "symbol": symbol,
            "rows_inserted": rows,
            "period_start": df["date"].min(),
            "period_end": df["date"].max(),
            "status": "success",
            "error_message": None,
        }

        logger.info(f"  ✓ {symbol}: {rows} rows inserted ({df['date'].min()} → {df['date'].max()})")
        return log_entry

    except Exception as e:
        logger.error(f"  ✗ {symbol}: {e}")
        return {
            "symbol": symbol,
            "rows_inserted": 0,
            "period_start": None,
            "period_end": None,
            "status": "error",
            "error_message": str(e),
        }


def save_ingestion_log(engine, logs: list):
    """Persist ingestion log entries."""
    df_log = pd.DataFrame(logs)
    df_log.to_sql(
        "ingestion_log",
        engine,
        schema="raw",
        if_exists="append",
        index=False,
    )


def main():
    parser = argparse.ArgumentParser(description="Stock data ingestion → RAW layer")
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS, help="Stock tickers")
    parser.add_argument("--period", default=DEFAULT_PERIOD, help="yfinance period (1d, 5d, 1mo, 6mo, 1y, 5y)")
    args = parser.parse_args()

    engine = get_engine()
    logger.info(f"Starting ingestion: {args.symbols} | period={args.period}")

    # Limpar raw antes de re-ingestão (idempotente)
    with engine.begin() as conn:
        for symbol in args.symbols:
            conn.execute(
                text("DELETE FROM raw.stock_prices WHERE symbol = :s"),
                {"s": symbol},
            )

    logs = []
    for symbol in args.symbols:
        result = ingest_stock(engine, symbol, args.period)
        logs.append(result)

    save_ingestion_log(engine, logs)

    success = sum(1 for l in logs if l["status"] == "success")
    logger.info(f"Ingestion complete: {success}/{len(logs)} symbols succeeded.")


if __name__ == "__main__":
    main()
