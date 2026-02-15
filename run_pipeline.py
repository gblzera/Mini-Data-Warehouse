"""
Pipeline completo: Ingestão → Staging → Analytics.

Uso:
    python run_pipeline.py
    python run_pipeline.py --symbols NVDA AAPL --period 6mo
"""

import argparse
import logging
import time

from ingest.ingest_stocks import main as ingest_main
from transform.staging import main as staging_main
from transform.analytics import main as analytics_main

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run():
    start = time.time()
    logger.info("=" * 50)
    logger.info("MINI DATA WAREHOUSE - Pipeline Start")
    logger.info("=" * 50)

    # Etapa 1: Ingestão
    logger.info("\n📥 ETAPA 1/3 — Ingestão (API → RAW)")
    ingest_main()

    # Etapa 2: Staging
    logger.info("\n🔄 ETAPA 2/3 — Transformação (RAW → STAGING)")
    staging_main()

    # Etapa 3: Analytics
    logger.info("\n📊 ETAPA 3/3 — Métricas (STAGING → ANALYTICS)")
    analytics_main()

    elapsed = time.time() - start
    logger.info(f"\n{'=' * 50}")
    logger.info(f"Pipeline complete in {elapsed:.1f}s ✓")
    logger.info(f"{'=' * 50}")


if __name__ == "__main__":
    run()
