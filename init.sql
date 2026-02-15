-- ============================================
-- Mini Data Warehouse - Schema Initialization
-- ============================================

-- Schemas por camada
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;

-- ============================================
-- CAMADA RAW - dados brutos da API
-- ============================================
CREATE TABLE IF NOT EXISTS raw.stock_prices (
    id              SERIAL PRIMARY KEY,
    symbol          VARCHAR(10) NOT NULL,
    date            DATE NOT NULL,
    open            NUMERIC(12,4),
    high            NUMERIC(12,4),
    low             NUMERIC(12,4),
    close           NUMERIC(12,4),
    volume          BIGINT,
    ingested_at     TIMESTAMP DEFAULT NOW()
);

-- Controle de ingestão
CREATE TABLE IF NOT EXISTS raw.ingestion_log (
    id              SERIAL PRIMARY KEY,
    symbol          VARCHAR(10) NOT NULL,
    rows_inserted   INTEGER,
    period_start    DATE,
    period_end      DATE,
    status          VARCHAR(20) DEFAULT 'success',
    error_message   TEXT,
    created_at      TIMESTAMP DEFAULT NOW()
);

-- ============================================
-- CAMADA STAGING - dados limpos e padronizados
-- ============================================
CREATE TABLE IF NOT EXISTS staging.stock_prices (
    symbol          VARCHAR(10) NOT NULL,
    date            DATE NOT NULL,
    open            NUMERIC(12,4),
    high            NUMERIC(12,4),
    low             NUMERIC(12,4),
    close           NUMERIC(12,4),
    volume          BIGINT,
    daily_range     NUMERIC(12,4),
    daily_return    NUMERIC(10,6),
    processed_at    TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (symbol, date)
);

-- ============================================
-- CAMADA ANALYTICS - métricas calculadas
-- ============================================
CREATE TABLE IF NOT EXISTS analytics.stock_metrics (
    symbol              VARCHAR(10) NOT NULL,
    date                DATE NOT NULL,
    close               NUMERIC(12,4),
    volume              BIGINT,
    daily_return        NUMERIC(10,6),
    ma_7                NUMERIC(12,4),
    ma_20               NUMERIC(12,4),
    ma_50               NUMERIC(12,4),
    volatility_20d      NUMERIC(10,6),
    cumulative_return   NUMERIC(10,6),
    volume_ma_20        NUMERIC(18,2),
    rsi_14              NUMERIC(8,4),
    processed_at        TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (symbol, date)
);

-- View resumo para dashboard
CREATE OR REPLACE VIEW analytics.v_latest_summary AS
SELECT
    symbol,
    MAX(date) AS last_date,
    (ARRAY_AGG(close ORDER BY date DESC))[1] AS last_close,
    (ARRAY_AGG(ma_20 ORDER BY date DESC))[1] AS last_ma_20,
    (ARRAY_AGG(cumulative_return ORDER BY date DESC))[1] AS total_return,
    (ARRAY_AGG(volatility_20d ORDER BY date DESC))[1] AS current_volatility,
    (ARRAY_AGG(rsi_14 ORDER BY date DESC))[1] AS current_rsi,
    COUNT(*) AS total_records
FROM analytics.stock_metrics
GROUP BY symbol;

-- Índices para performance
CREATE INDEX IF NOT EXISTS idx_raw_symbol_date ON raw.stock_prices(symbol, date);
CREATE INDEX IF NOT EXISTS idx_staging_symbol ON staging.stock_prices(symbol);
CREATE INDEX IF NOT EXISTS idx_analytics_symbol ON analytics.stock_metrics(symbol);
CREATE INDEX IF NOT EXISTS idx_analytics_date ON analytics.stock_metrics(date);
