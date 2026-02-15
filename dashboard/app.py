"""
Dashboard Streamlit — Mini Data Warehouse.

Uso:
    streamlit run dashboard/app.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from db.connection import get_engine

# ── Config ──────────────────────────────────────────
st.set_page_config(
    page_title="Mini DW — Stock Analytics",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Mini Data Warehouse — Stock Analytics")
st.caption("Pipeline: yfinance API → RAW → STAGING → ANALYTICS → Dashboard")


# ── Data ────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_data():
    engine = get_engine()
    df = pd.read_sql("SELECT * FROM analytics.stock_metrics ORDER BY symbol, date", engine)
    df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(ttl=300)
def load_summary():
    engine = get_engine()
    return pd.read_sql("SELECT * FROM analytics.v_latest_summary", engine)


try:
    df = load_data()
    summary = load_summary()
except Exception as e:
    st.error(f"Erro ao conectar no banco: {e}")
    st.info("Execute o pipeline primeiro: `python run_pipeline.py`")
    st.stop()

if df.empty:
    st.warning("Sem dados. Execute o pipeline: `python run_pipeline.py`")
    st.stop()

# ── Sidebar ─────────────────────────────────────────
symbols = sorted(df["symbol"].unique())
selected = st.sidebar.multiselect("Ações", symbols, default=symbols)

if not selected:
    st.warning("Selecione pelo menos uma ação.")
    st.stop()

filtered = df[df["symbol"].isin(selected)]

# ── KPIs ────────────────────────────────────────────
st.markdown("### Resumo Atual")
cols = st.columns(len(selected))

for i, sym in enumerate(selected):
    s = summary[summary["symbol"] == sym]
    if s.empty:
        continue
    s = s.iloc[0]
    with cols[i]:
        ret = s["total_return"]
        st.metric(
            label=sym,
            value=f"${s['last_close']:.2f}",
            delta=f"{ret:.2%}" if pd.notna(ret) else "N/A",
        )
        if pd.notna(s.get("current_rsi")):
            rsi = s["current_rsi"]
            rsi_label = "Overbought" if rsi > 70 else "Oversold" if rsi < 30 else "Neutral"
            st.caption(f"RSI: {rsi:.1f} ({rsi_label})")

st.divider()

# ── Chart: Preço + Médias Móveis ────────────────────
st.markdown("### Preço & Médias Móveis")

fig_price = go.Figure()
for sym in selected:
    d = filtered[filtered["symbol"] == sym]
    fig_price.add_trace(go.Scatter(x=d["date"], y=d["close"], name=f"{sym} Close", mode="lines"))
    fig_price.add_trace(go.Scatter(
        x=d["date"], y=d["ma_20"], name=f"{sym} MA20",
        mode="lines", line=dict(dash="dash"), opacity=0.6,
    ))

fig_price.update_layout(
    height=450, template="plotly_white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    xaxis_title="", yaxis_title="Preço (USD)",
)
st.plotly_chart(fig_price, use_container_width=True)

# ── Chart: Retorno Acumulado ────────────────────────
st.markdown("### Retorno Acumulado")

fig_ret = go.Figure()
for sym in selected:
    d = filtered[filtered["symbol"] == sym]
    fig_ret.add_trace(go.Scatter(
        x=d["date"],
        y=d["cumulative_return"] * 100,
        name=sym,
        mode="lines",
    ))

fig_ret.update_layout(
    height=400, template="plotly_white",
    yaxis_title="Retorno (%)", xaxis_title="",
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
fig_ret.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
st.plotly_chart(fig_ret, use_container_width=True)

# ── Charts lado a lado: Volatilidade & RSI ──────────
col1, col2 = st.columns(2)

with col1:
    st.markdown("### Volatilidade (20d)")
    fig_vol = go.Figure()
    for sym in selected:
        d = filtered[filtered["symbol"] == sym]
        fig_vol.add_trace(go.Scatter(x=d["date"], y=d["volatility_20d"], name=sym, mode="lines"))
    fig_vol.update_layout(height=350, template="plotly_white", showlegend=True)
    st.plotly_chart(fig_vol, use_container_width=True)

with col2:
    st.markdown("### RSI (14)")
    fig_rsi = go.Figure()
    for sym in selected:
        d = filtered[filtered["symbol"] == sym]
        fig_rsi.add_trace(go.Scatter(x=d["date"], y=d["rsi_14"], name=sym, mode="lines"))
    fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.5, annotation_text="Overbought")
    fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.5, annotation_text="Oversold")
    fig_rsi.update_layout(height=350, template="plotly_white", showlegend=True)
    st.plotly_chart(fig_rsi, use_container_width=True)

# ── Volume ──────────────────────────────────────────
st.markdown("### Volume")
fig_vol2 = go.Figure()
for sym in selected:
    d = filtered[filtered["symbol"] == sym]
    fig_vol2.add_trace(go.Bar(x=d["date"], y=d["volume"], name=sym, opacity=0.6))
fig_vol2.update_layout(
    height=300, template="plotly_white", barmode="group",
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_vol2, use_container_width=True)

# ── Footer ──────────────────────────────────────────
st.divider()
st.caption("Mini Data Warehouse | Pipeline: yfinance → PostgreSQL (RAW → STAGING → ANALYTICS) → Streamlit")
