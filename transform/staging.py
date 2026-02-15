"""
Transformação RAW → STAGING.

Responsabilidades:
  - Padronizar tipos e nomes
  - Remover duplicatas
  - Calcular campos derivados básicos (daily_range, daily_return)
  - Garantir qualidade dos dados

Uso:
    python -m transform.staging
"""

import logging

import pandas as pd
from sqlalchemy import text

from db.connection import get_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def extract_raw(engine) -> pd.DataFrame:
    """Read raw layer data."""
    query = """
        SELECT symbol, date, open, high, low, close, volume
        FROM raw.stock_prices
        ORDER BY symbol, date
    """
    df = pd.read_sql(query, engine)
    logger.info(f"Extracted {len(df)} rows from raw.stock_prices")
    return df


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Apply staging transformations."""
    initial_rows = len(df)

    # 1. Tipos
    df["date"] = pd.to_datetime(df["date"]).dt.date
    for col in ["open", "high", "low", "close"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").astype("Int64")

    # 2. Remover duplicatas (manter última ingestão)
    df = df.drop_duplicates(subset=["symbol", "date"], keep="last")

    # 3. Remover linhas sem close (dado essencial)
    df = df.dropna(subset=["close"])

    # 4. Campos derivados
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)

    # Range intraday
    df["daily_range"] = df["high"] - df["low"]

    # Retorno diário por símbolo
    df["daily_return"] = df.groupby("symbol")["close"].pct_change()

    final_rows = len(df)
    logger.info(f"Transformed: {initial_rows} → {final_rows} rows ({initial_rows - final_rows} removed)")

    return df


def load_staging(engine, df: pd.DataFrame):
    """Load into staging.stock_prices (full replace)."""
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE staging.stock_prices"))

    df.to_sql(
        "stock_prices",
        engine,
        schema="staging",
        if_exists="append",
        index=False,
        method="multi",
    )
    logger.info(f"Loaded {len(df)} rows into staging.stock_prices")


def main():
    engine = get_engine()
    logger.info("Starting RAW → STAGING transformation")

    df = extract_raw(engine)
    if df.empty:
        logger.warning("No data in raw layer. Run ingestion first.")
        return

    df = transform(df)
    load_staging(engine, df)

    logger.info("STAGING transformation complete ✓")


if __name__ == "__main__":
    main()
