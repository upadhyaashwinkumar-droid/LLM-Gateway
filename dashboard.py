import logging
from pathlib import Path

import pandas as pd
import streamlit as st

LOG_FILE = Path(__file__).with_name("monitoring_logs.csv")
PROVIDERS = ["gemini", "groq", "openai"]
logger = logging.getLogger(__name__)

st.set_page_config(page_title="SmartLLM Gateway", page_icon="📊", layout="wide")
st.title("📊 SmartLLM Gateway Dashboard")
st.caption("Monitor LLM provider performance and reliability. Data refreshes every 10 seconds.")


def load_data():
    if not LOG_FILE.exists() or LOG_FILE.stat().st_size == 0:
        return pd.DataFrame()
    try:
        data = pd.read_csv(LOG_FILE)
        for column in ("provider", "status", "latency_ms", "timestamp", "error", "fallback", "fallback_to"):
            if column not in data.columns:
                data[column] = "" if column != "latency_ms" else pd.NA
        data["latency_ms"] = pd.to_numeric(data["latency_ms"], errors="coerce")
        data["timestamp"] = pd.to_datetime(data["timestamp"], errors="coerce")
        return data
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        logger.exception("Could not read monitoring CSV")
        return pd.DataFrame()


@st.fragment(run_every="10s")
def render_dashboard():
    data = load_data()
    if data.empty:
        st.info("No monitoring data yet. Requests will appear here automatically.")
        return

    selected = st.multiselect("Providers", PROVIDERS, default=PROVIDERS)
    data = data[data["provider"].isin(selected)]
    total = len(data)
    successful = int((data["status"] == "success").sum())
    failed = int((data["status"] == "failed").sum())
    success_rate = successful / total * 100 if total else 0
    cols = st.columns(4)
    cols[0].metric("Total Requests", total)
    cols[1].metric("Successful", successful)
    cols[2].metric("Failed", failed)
    cols[3].metric("Success Rate", f"{success_rate:.1f}%")

    st.subheader("Provider latency and request statistics")
    if total:
        stats = data.groupby("provider").agg(
            total_requests=("provider", "size"),
            average_latency_ms=("latency_ms", "mean"),
            successful=("status", lambda values: int((values == "success").sum())),
            failed=("status", lambda values: int((values == "failed").sum())),
        ).reindex(PROVIDERS).dropna(how="all").reset_index()
        st.dataframe(stats, width="stretch", hide_index=True)
        latency = data.groupby("provider")["latency_ms"].mean().reindex(PROVIDERS).dropna()
        st.bar_chart(latency, y_label="Average latency (ms)")

    failures = data[data["status"] == "failed"].copy()
    st.subheader("Failure analysis")
    if failures.empty:
        st.caption("No failed requests in this selection.")
    else:
        failures["error_summary"] = failures["error"].fillna("").replace("", "Unspecified error")
        st.dataframe(failures.groupby(["provider", "error_summary"]).size().reset_index(name="count"), width="stretch", hide_index=True)

    st.subheader("Fallback events")
    fallback_events = data[(data["fallback"].astype(str).str.lower() == "yes") | (data["fallback_to"].fillna("") != "")]
    if fallback_events.empty:
        st.caption("No fallback events in this selection.")
    else:
        st.dataframe(fallback_events[["timestamp", "provider", "fallback_to", "error", "latency_ms"]], width="stretch", hide_index=True)

    st.subheader("Request history")
    st.dataframe(data.sort_values("timestamp", ascending=False, na_position="last"), width="stretch", hide_index=True)


render_dashboard()
