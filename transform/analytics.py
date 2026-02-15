"""
Transformação STAGING → ANALYTICS.

Calcula métricas financeiras:
  - Médias móveis (7, 20, 50 dias)
  - Volatilidade 20 dias
  - Retorno acumulado
  - RSI (14 períodos)
  - Média móvel de volume

Uso:
    python -m transform.analytics
"""

import logging

import numpy as np
import pandas as pd
from sqlalchemy import text

from db.connection import get_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def extract_staging(engine) -> pd.DataFrame:
    """Read staging layer data."""
    query = """
        SELECT symbol, date, close, volume, daily_return
        FROM staging.stock_prices
        ORDER BY symbol, date
    """
    df = pd.read_sql(query, engine)
    logger.info(f"Extracted {len(df)} rows from staging.stock_prices")
    return df


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Compute Relative Strength Index."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Compute analytics metrics per symbol."""
    results = []

    for symbol, group in df.groupby("symbol"):
        g = group.sort_values("date").copy()

        # Médias móveis
        g["ma_7"] = g["close"].rolling(7, min_periods=1).mean()
        g["ma_20"] = g["close"].rolling(20, min_periods=1).mean()
        g["ma_50"] = g["close"].rolling(50, min_periods=1).mean()

        # Volatilidade (desvio padrão dos retornos em janela de 20 dias)
        g["volatility_20d"] = g["daily_return"].rolling(20, min_periods=5).std()

        # Retorno acumulado desde o início
        g["cumulative_return"] = g["close"] / g["close"].iloc[0] - 1

        # Média móvel de volume
        g["volume_ma_20"] = g["volume"].rolling(20, min_periods=1).mean()

        # RSI 14
        g["rsi_14"] = compute_rsi(g["close"], 14)

        results.append(g)
        logger.info(f"  {symbol}: {len(g)} records, return={g['cumulative_return'].iloc[-1]:.2%}")

    df_out = pd.concat(results, ignore_index=True)
    logger.info(f"Analytics computed: {len(df_out)} total rows")
    return df_out


def load_analytics(engine, df: pd.DataFrame):
    """Load into analytics.stock_metrics (full replace)."""
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE analytics.stock_metrics"))

    df.to_sql(
        "stock_metrics",
        engine,
        schema="analytics",
        if_exists="append",
        index=False,
        method="multi",
    )
    logger.info(f"Loaded {len(df)} rows into analytics.stock_metrics")


def main():
    engine = get_engine()
    logger.info("Starting STAGING → ANALYTICS transformation")

    df = extract_staging(engine)
    if df.empty:
        logger.warning("No data in staging layer. Run staging transformation first.")
        return

    df = transform(df)
    load_analytics(engine, df)

    logger.info("ANALYTICS transformation complete ✓")


if __name__ == "__main__":
    main()
