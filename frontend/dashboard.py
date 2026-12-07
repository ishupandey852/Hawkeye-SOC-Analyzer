"""
frontend/dashboard.py - Modern SOC Command Dashboard for Hawkeye SOC Analyzer.

Run with:
    streamlit run frontend/dashboard.py
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE = os.getenv("API_BASE", "http://localhost:8000")

st.set_page_config(
    page_title="Hawkeye SOC Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Premium Dark Glassmorphic CSS ─────────────────────────────────────────────
st.markdown(
    """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

  :root {
    --bg-main: #060913;
    --bg-card: rgba(15, 23, 42, 0.72);
    --border-subtle: rgba(148, 163, 184, 0.14);
    --accent-cyan: #38bdf8;
    --accent-indigo: #818cf8;
    --sev-high: #ef4444;
    --sev-med: #f59e0b;
    --sev-low: #10b981;
  }

  html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #f1f5f9;
  }

  .stApp, [data-testid="stAppViewContainer"] {
    background:
      radial-gradient(ellipse 80% 50% at 20% -10%, rgba(56, 189, 248, 0.12), transparent),
      radial-gradient(ellipse 60% 40% at 85% 0%, rgba(99, 102, 241, 0.10), transparent),
      var(--bg-main);
  }

  /* Hide default Streamlit header chrome for a cleaner app look */
  header[data-testid="stHeader"] {
    background: rgba(6, 9, 19, 0.65);
    backdrop-filter: blur(10px);
  }

  /* Sidebar Styling */
  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1120 0%, #070b14 100%);
    border-right: 1px solid var(--border-subtle);
  }

  .brand-box {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.14), rgba(99, 102, 241, 0.10));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 14px;
    padding: 1rem 1.1rem;
    margin-bottom: 0.75rem;
  }
  .brand-title {
    font-size: 1.25rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #f8fafc;
    margin: 0;
  }
  .brand-sub {
    font-size: 0.76rem;
    color: #94a3b8;
    margin-top: 0.2rem;
  }

  /* Sidebar Navigation Radio Pills */
  [data-testid="stSidebar"] [role="radiogroup"] > label {
    background: rgba(15, 23, 42, 0.45);
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 0.55rem 0.85rem;
    margin-bottom: 0.35rem;
    transition: all 0.18s ease;
    font-weight: 600;
  }
  [data-testid="stSidebar"] [role="radiogroup"] > label:hover {
    background: rgba(30, 41, 59, 0.85);
    border-color: rgba(56, 189, 248, 0.35);
    transform: translateX(3px);
  }

  /* Hero Command Banner */
  .hero-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    background: linear-gradient(120deg, rgba(15, 23, 42, 0.92) 0%, rgba(17, 24, 39, 0.78) 100%);
    border: 1px solid rgba(56, 189, 248, 0.22);
    border-radius: 16px;
    padding: 1.25rem 1.6rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 14px 32px -12px rgba(0, 0, 0, 0.6);
    backdrop-filter: blur(14px);
  }
  .hero-left {
    display: flex;
    align-items: center;
    gap: 1rem;
  }
  .hero-title {
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #f8fafc;
    margin: 0;
  }
  .hero-desc {
    color: #94a3b8;
    font-size: 0.86rem;
    margin-top: 0.2rem;
  }
  .pulse-ring {
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7);
    animation: pulse-green 2s infinite;
    flex-shrink: 0;
  }
  .pulse-ring.offline {
    background: #ef4444;
    box-shadow: 0 0 12px rgba(239, 68, 68, 0.7);
    animation: none;
  }
  @keyframes pulse-green {
    0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.65); }
    70% { box-shadow: 0 0 0 10px rgba(16, 185, 129, 0); }
    100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
  }

  .status-chip {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 700;
    padding: 0.42rem 0.9rem;
    border-radius: 999px;
    letter-spacing: 0.03em;
  }
  .chip-ok {
    background: rgba(16, 185, 129, 0.14);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.35);
  }
  .chip-warn {
    background: rgba(239, 68, 68, 0.15);
    color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.4);
  }

  /* Custom Bento KPI Cards */
  .kpi-card {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.88) 0%, rgba(10, 15, 28, 0.94) 100%);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s ease, border-color 0.2s ease;
    box-shadow: 0 8px 24px -10px rgba(0, 0, 0, 0.55);
  }
  .kpi-card:hover {
    transform: translateY(-3px);
    border-color: rgba(56, 189, 248, 0.4);
  }
  .kpi-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: var(--accent-color, #38bdf8);
  }
  .kpi-label {
    font-size: 0.73rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #94a3b8;
  }
  .kpi-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 2.05rem;
    font-weight: 700;
    color: #f8fafc;
    margin: 0.35rem 0 0.2rem 0;
    line-height: 1.1;
  }
  .kpi-sub {
    font-size: 0.76rem;
    color: #64748b;
  }

  /* Bordered Streamlit Containers (Chart Cards) */
  [data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(15, 23, 42, 0.62);
    border: 1px solid rgba(148, 163, 184, 0.13) !important;
    border-radius: 14px !important;
    padding: 0.5rem 0.75rem;
    backdrop-filter: blur(10px);
  }

  /* Alert Feed Cards */
  .alert-row {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    background: rgba(15, 23, 42, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-left: 4px solid #64748b;
    border-radius: 10px;
    padding: 0.9rem 1.15rem;
    margin-bottom: 0.65rem;
    transition: background 0.15s ease;
  }
  .alert-row:hover {
    background: rgba(30, 41, 59, 0.78);
  }
  .alert-row.high { border-left-color: #ef4444; }
  .alert-row.medium { border-left-color: #f59e0b; }
  .alert-row.low { border-left-color: #10b981; }

  .alert-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
  }
  .badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    letter-spacing: 0.04em;
  }
  .badge-high { background: rgba(239, 68, 68, 0.2); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.45); }
  .badge-medium { background: rgba(245, 158, 11, 0.2); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.45); }
  .badge-low { background: rgba(16, 185, 129, 0.2); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.45); }

  /* Primary & Secondary Buttons */
  .stButton > button {
    background: linear-gradient(135deg, #0284c7 0%, #4f46e5 100%);
    color: #ffffff;
    border: 1px solid rgba(125, 211, 252, 0.25);
    border-radius: 10px;
    font-weight: 600;
    padding: 0.52rem 1.1rem;
    transition: all 0.18s ease;
  }
  .stButton > button:hover {
    background: linear-gradient(135deg, #0ea5e9 0%, #6366f1 100%);
    box-shadow: 0 8px 20px rgba(79, 70, 229, 0.35);
    transform: translateY(-1px);
  }

  /* File Uploader */
  [data-testid="stFileUploader"] {
    background: rgba(15, 23, 42, 0.65);
    border: 1.5px dashed rgba(56, 189, 248, 0.38);
    border-radius: 14px;
    padding: 1.25rem;
  }
  [data-testid="stFileUploader"]:hover {
    border-color: #38bdf8;
    background: rgba(15, 23, 42, 0.9);
  }
</style>
""",
    unsafe_allow_html=True,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def api_get(path: str, params: dict | None = None) -> dict | None:
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=5)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        if path != "/health":
            st.error(f"API error [{path}]: {e}")
        return None


def render_hero(title: str, subtitle: str, online: bool, chip_text: str, chip_warn: bool = False) -> None:
    dot_cls = "pulse-ring" if online else "pulse-ring offline"
    chip_cls = "status-chip chip-warn" if chip_warn else "status-chip chip-ok"
    st.markdown(
        f"""
        <div class="hero-banner">
          <div class="hero-left">
            <div class="{dot_cls}"></div>
            <div>
              <div class="hero-title">{title}</div>
              <div class="hero-desc">{subtitle}</div>
            </div>
          </div>
          <div class="{chip_cls}">{chip_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi(label: str, value: str, sub: str, accent: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card" style="--accent-color: {accent};">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value">{value}</div>
          <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0", family="Plus Jakarta Sans, sans-serif", size=12),
        margin=dict(l=8, r=8, t=24, b=8),
        legend=dict(
            bgcolor="rgba(15, 23, 42, 0.85)",
            bordercolor="rgba(148, 163, 184, 0.2)",
            borderwidth=1,
        ),
    )
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.09)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.09)", zeroline=False)
    return fig


# ── Sidebar ───────────────────────────────────────────────────────────────────

health = api_get("/health")
api_online = bool(health)

with st.sidebar:
    st.markdown(
        """
        <div class="brand-box">
          <div class="brand-title">🛡️ Hawkeye SOC</div>
          <div class="brand-sub">AI Threat & Log Intelligence</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        ["📊 Dashboard", "🚨 Alerts", "📋 Log Explorer", "📤 Upload Logs", "📈 Reports"],
        label_visibility="collapsed",
    )

    st.markdown("---")

    col_s1, col_s2 = st.columns([1.4, 1])
    with col_s1:
        if api_online:
            st.success("API Online")
        else:
            st.error("API Offline")
    with col_s2:
        if st.button("🔄 Sync", use_container_width=True):
            st.rerun()

    if not api_online:
        st.caption("Run backend:\n`python -m uvicorn backend.main:app --reload`")

    auto_refresh = st.toggle("Live Auto-Refresh (30s)", value=False)
    st.caption(f"Synced: {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════

if page == "📊 Dashboard":
    if api_online:
        alert_summary = api_get("/alerts/summary") or {}
        log_stats = api_get("/logs/stats") or {}

        total_alerts = alert_summary.get("total", 0)
        unresolved = alert_summary.get("unresolved", 0)
        by_sev = alert_summary.get("by_severity", {})
        total_logs = log_stats.get("total_entries", 0)

        render_hero(
            "Hawkeye Security Operations Center",
            "Unified telemetry, rule-based correlation, and ML anomaly detection",
            online=True,
            chip_text=f"{unresolved} UNRESOLVED ALERTS" if unresolved else "THREAT LEVEL: LOW",
            chip_warn=unresolved > 0,
        )

        # ── Bento KPI Row ──────────────────────────────────────────────────────
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1:
            render_kpi("Total Logs", f"{total_logs:,}", "Ingested events", "#38bdf8")
        with k2:
            render_kpi("Total Alerts", f"{total_alerts:,}", f"{unresolved} open", "#818cf8")
        with k3:
            render_kpi("High Severity", f"{by_sev.get('HIGH', 0)}", "Immediate triage", "#ef4444")
        with k4:
            render_kpi("Medium Severity", f"{by_sev.get('MEDIUM', 0)}", "Investigate soon", "#f59e0b")
        with k5:
            render_kpi("Low Severity", f"{by_sev.get('LOW', 0)}", "Informational", "#10b981")

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

        # ── Row 2: Alert Types & Top Source IPs ────────────────────────────────
        c_left, c_right = st.columns(2)

        with c_left:
            with st.container(border=True):
                st.markdown("#### 🔥 Alerts by Detection Type")
                by_type = alert_summary.get("by_type", [])
                if by_type:
                    df_type = pd.DataFrame(by_type).rename(
                        columns={"type": "Alert Type", "count": "Count"}
                    )
                    fig = px.bar(
                        df_type,
                        x="Count",
                        y="Alert Type",
                        orientation="h",
                        color="Count",
                        color_continuous_scale=["#38bdf8", "#ef4444"],
                    )
                    style_plotly(fig)
                    fig.update_coloraxes(showscale=False)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No alert data yet. Upload logs to start detection.")

        with c_right:
            with st.container(border=True):
                st.markdown("#### 🌐 Top Source IP Addresses")
                top_ips = log_stats.get("top_ips", [])
                if top_ips:
                    df_ips = pd.DataFrame(top_ips).rename(
                        columns={"ip": "IP Address", "count": "Requests"}
                    )
                    fig2 = px.bar(
                        df_ips,
                        x="Requests",
                        y="IP Address",
                        orientation="h",
                        color="Requests",
                        color_continuous_scale=["#38bdf8", "#f59e0b"],
                    )
                    style_plotly(fig2)
                    fig2.update_coloraxes(showscale=False)
                    st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("No log traffic recorded yet.")

        # ── Row 3: 3 Donut Charts ──────────────────────────────────────────────
        d1, d2, d3 = st.columns(3)

        with d1:
            with st.container(border=True):
                st.markdown("#### 🎯 Severity Distribution")
                sev_rows = [
                    {"Severity": k, "Count": v}
                    for k, v in by_sev.items()
                    if v and v > 0
                ]
                if sev_rows:
                    fig_sev = px.pie(
                        pd.DataFrame(sev_rows),
                        values="Count",
                        names="Severity",
                        color="Severity",
                        color_discrete_map={
                            "HIGH": "#ef4444",
                            "MEDIUM": "#f59e0b",
                            "LOW": "#10b981",
                        },
                        hole=0.6,
                    )
                    style_plotly(fig_sev)
                    st.plotly_chart(fig_sev, use_container_width=True)
                else:
                    st.info("No severity breakdown yet.")

        with d2:
            with st.container(border=True):
                st.markdown("#### 📡 HTTP Status Codes")
                status_dist = log_stats.get("status_dist", [])
                if status_dist:
                    df_status = pd.DataFrame(status_dist)
                    df_status["status"] = df_status["status"].astype(str)
                    color_map = {}
                    for s in df_status["status"]:
                        if s.startswith("2"):
                            color_map[s] = "#10b981"
                        elif s.startswith("3"):
                            color_map[s] = "#38bdf8"
                        elif s.startswith("4"):
                            color_map[s] = "#f59e0b"
                        elif s.startswith("5"):
                            color_map[s] = "#ef4444"
                        else:
                            color_map[s] = "#94a3b8"
                    fig3 = px.pie(
                        df_status,
                        values="count",
                        names="status",
                        color="status",
                        color_discrete_map=color_map,
                        hole=0.6,
                    )
                    style_plotly(fig3)
                    st.plotly_chart(fig3, use_container_width=True)
                else:
                    st.info("No HTTP status metrics yet.")

        with d3:
            with st.container(border=True):
                st.markdown("#### 🧠 Detection Engine Split")
                by_engine = alert_summary.get("by_engine", {})
                if by_engine:
                    fig4 = go.Figure(
                        go.Pie(
                            labels=list(by_engine.keys()),
                            values=list(by_engine.values()),
                            marker=dict(colors=["#38bdf8", "#818cf8", "#10b981"]),
                            hole=0.6,
                            textinfo="label+percent",
                        )
                    )
                    style_plotly(fig4)
                    st.plotly_chart(fig4, use_container_width=True)
                else:
                    st.info("No engine split data yet.")

        # ── Recent Alerts Feed ─────────────────────────────────────────────────
        with st.container(border=True):
            st.markdown("#### 🚨 Live Security Alert Feed")
            recent = alert_summary.get("recent_alerts", [])
            if recent:
                for a in recent:
                    sev = a.get("severity", "LOW")
                    cls = sev.lower()
                    ts = a.get("timestamp", "")[:16].replace("T", " ")
                    st.markdown(
                        f"""
                        <div class="alert-row {cls}">
                          <div class="alert-top">
                            <div>
                              <span class="badge badge-{cls}">{sev}</span>
                              <strong style="margin-left:8px; color:#f8fafc;">{a.get('alert_type')}</strong>
                            </div>
                            <span style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#94a3b8;">{ts}</span>
                          </div>
                          <div style="font-size:0.8rem; color:#94a3b8;">
                            Source: <code style="color:#7dd3fc;">{a.get('source_ip')}</code> &bull;
                            Risk Score: <strong style="color:#38bdf8;">{a.get('risk_score', 0):.1f}</strong>
                          </div>
                          <div style="font-size:0.83rem; color:#cbd5e1;">{a.get('description', '')[:160]}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No alerts yet. Open **Upload Logs** to ingest a log file.")
    else:
        render_hero(
            "Hawkeye Security Operations Center",
            "Start the FastAPI backend to stream live telemetry",
            online=False,
            chip_text="API OFFLINE",
            chip_warn=True,
        )
        st.warning("Backend API is offline. Start Uvicorn on port 8000 to view dashboard metrics.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ALERTS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "🚨 Alerts":
    render_hero(
        "Alert Triage & Management",
        "Filter active threats by severity, resolution status, or source IP",
        online=api_online,
        chip_text="ACTIVE TRIAGE" if api_online else "OFFLINE",
        chip_warn=not api_online,
    )

    if not api_online:
        st.warning("Backend API is offline.")
    else:
        with st.container(border=True):
            f1, f2, f3 = st.columns(3)
            with f1:
                sev_filter = st.selectbox("Severity Level", ["All", "HIGH", "MEDIUM", "LOW"])
            with f2:
                res_filter = st.selectbox("Resolution Status", ["All", "Unresolved", "Resolved"])
            with f3:
                ip_filter = st.text_input("Source IP Address", placeholder="e.g. 192.168.1.50")

        params = {"limit": 200}
        if sev_filter != "All":
            params["severity"] = sev_filter
        if res_filter == "Resolved":
            params["resolved"] = True
        if res_filter == "Unresolved":
            params["resolved"] = False
        if ip_filter:
            params["source_ip"] = ip_filter

        data = api_get("/alerts/", params) or {}
        alerts = data.get("alerts", [])

        st.caption(f"Showing **{len(alerts)}** of **{data.get('total', 0)}** matching alerts")

        if alerts:
            for a in alerts:
                sev = a.get("severity", "LOW")
                ts = a.get("timestamp", "")[:19].replace("T", " ")
                res_icon = "✅" if a.get("resolved") else "🔴"

                with st.expander(
                    f"{res_icon} [{sev}] {a.get('alert_type')}  |  {a.get('source_ip')}  |  {ts}"
                ):
                    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2])
                    c1.metric("Risk Score", f"{a.get('risk_score', 0):.1f}")
                    c2.metric("Engine", a.get("engine", "—"))
                    c3.metric("Origin", a.get("country") or "N/A")
                    with c4:
                        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
                        if not a.get("resolved"):
                            if st.button(f"✅ Mark Resolved", key=f"res_{a['id']}", use_container_width=True):
                                requests.patch(f"{API_BASE}/alerts/{a['id']}/resolve", timeout=5)
                                st.toast(f"Alert #{a['id']} resolved!")
                                st.rerun()
                        else:
                            st.success("Resolved")
                    st.markdown(f"**Details:** {a.get('description')}")
        else:
            st.info("No alerts match the current filters.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: LOG EXPLORER
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📋 Log Explorer":
    render_hero(
        "Normalized Log Explorer",
        "Search parsed Apache, SSH, and Syslog records across your environment",
        online=api_online,
        chip_text="LOG SEARCH" if api_online else "OFFLINE",
        chip_warn=not api_online,
    )

    if not api_online:
        st.warning("Backend API is offline.")
    else:
        with st.container(border=True):
            l1, l2, l3 = st.columns(3)
            with l1:
                type_filter = st.selectbox("Log Source", ["All", "apache", "ssh", "syslog"])
            with l2:
                ip_filter2 = st.text_input("Filter by Source IP", placeholder="e.g. 10.0.0.12")
            with l3:
                limit2 = st.slider("Max Rows", 20, 500, 100)

        params2 = {"limit": limit2}
        if type_filter != "All":
            params2["log_type"] = type_filter
        if ip_filter2:
            params2["source_ip"] = ip_filter2

        data2 = api_get("/logs/", params2) or {}
        entries = data2.get("entries", [])

        st.caption(f"Displaying **{len(entries)}** of **{data2.get('total', 0)}** stored log entries")

        if entries:
            df = pd.DataFrame(entries)
            if "timestamp" in df.columns:
                df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")

            def style_status(val):
                if pd.isna(val) or val is None:
                    return ""
                code = int(val) if str(val).isdigit() else 0
                if 200 <= code < 300:
                    return "color: #10b981; font-weight: 700;"
                if 300 <= code < 400:
                    return "color: #38bdf8; font-weight: 700;"
                if 400 <= code < 500:
                    return "color: #f59e0b; font-weight: 700;"
                if 500 <= code < 600:
                    return "color: #ef4444; font-weight: 700;"
                return ""

            display_cols = [
                c
                for c in ["timestamp", "source_ip", "action", "status", "path", "log_type", "country"]
                if c in df.columns
            ]

            styled_df = df[display_cols].style
            if "status" in df.columns:
                if hasattr(styled_df, "map"):
                    styled_df = styled_df.map(style_status, subset=["status"])
                else:
                    styled_df = styled_df.applymap(style_status, subset=["status"])

            st.dataframe(styled_df, use_container_width=True, height=460)

            if "timestamp" in df.columns and "log_type" in df.columns:
                with st.container(border=True):
                    st.markdown("#### 📅 Event Volume Timeline")
                    df_t = df.copy()
                    df_t["ts"] = pd.to_datetime(df_t["timestamp"])
                    df_t["minute"] = df_t["ts"].dt.floor("min")
                    timeline = df_t.groupby(["minute", "log_type"]).size().reset_index(name="count")
                    if not timeline.empty:
                        fig_t = px.area(
                            timeline,
                            x="minute",
                            y="count",
                            color="log_type",
                            color_discrete_sequence=["#38bdf8", "#f59e0b", "#10b981"],
                        )
                        style_plotly(fig_t)
                        st.plotly_chart(fig_t, use_container_width=True)
        else:
            st.info("No log entries found. Upload a log file to populate the explorer.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: UPLOAD LOGS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📤 Upload Logs":
    render_hero(
        "Log Ingestion & Analysis",
        "Upload raw logs or test with built-in sample datasets in one click",
        online=api_online,
        chip_text="INGESTION READY" if api_online else "OFFLINE",
        chip_warn=not api_online,
    )

    if not api_online:
        st.error("⚠️ Cannot upload logs while the Backend API is offline.")
    else:
        col_up, col_sample = st.columns([1.35, 1])

        with col_up:
            with st.container(border=True):
                st.markdown("#### 📤 Upload Custom Log File")
                uploaded = st.file_uploader(
                    "Drop an Apache, SSH, or Syslog file (.log, .txt, .gz)",
                    type=["log", "txt", "gz"],
                    accept_multiple_files=False,
                )

                u1, u2 = st.columns(2)
                with u1:
                    log_type_hint = st.selectbox(
                        "Log Format",
                        ["Auto", "apache", "ssh", "syslog"],
                    )
                with u2:
                    st.markdown("<div style='height:1.85rem;'></div>", unsafe_allow_html=True)
                    enrich_geo = st.checkbox("Enable GeoIP Enrichment", value=False)

                if uploaded:
                    params4 = {"enrich_geo": enrich_geo}
                    if log_type_hint != "Auto":
                        params4["log_type"] = log_type_hint

                    if st.button("🔍 Analyze Uploaded File", use_container_width=True):
                        with st.spinner("Parsing entries and running detection engines…"):
                            try:
                                files = {"file": (uploaded.name, uploaded.getvalue(), "text/plain")}
                                r = requests.post(
                                    f"{API_BASE}/logs/upload",
                                    files=files,
                                    params=params4,
                                    timeout=60,
                                )
                                result = r.json()
                                if r.status_code == 200:
                                    st.success("Analysis complete!")
                                    m1, m2, m3 = st.columns(3)
                                    m1.metric("Lines Parsed", result.get("lines_parsed", 0))
                                    m2.metric("Entries Saved", result.get("entries_saved", 0))
                                    m3.metric("Alerts Created", result.get("alerts_generated", 0))
                                else:
                                    st.error(f"Analysis failed: {result}")
                            except Exception as e:
                                st.error(f"Upload failed: {e}")

        with col_sample:
            with st.container(border=True):
                st.markdown("#### ⚡ Quick-Load Sample Datasets")
                st.caption("Test the detection pipeline immediately using bundled attack & traffic logs.")

                for fname, label, desc in [
                    ("sample_apache.log", "🌐 Run Apache Web Logs", "HTTP scans, 404 bursts & suspicious paths"),
                    ("sample_ssh.log", "🔑 Run SSH Auth Logs", "Brute-force login attempts & invalid users"),
                    ("sample_syslog.log", "⚙️ Run System Logs", "Kernel, service & privilege events"),
                ]:
                    st.markdown(f"**{label}** — <span style='color:#94a3b8; font-size:0.82rem;'>{desc}</span>", unsafe_allow_html=True)
                    if st.button(f"Load {fname}", key=f"btn_{fname}", use_container_width=True):
                        sample_path = os.path.join(
                            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "data",
                            fname,
                        )
                        if os.path.exists(sample_path):
                            with open(sample_path, "rb") as f:
                                files = {"file": (fname, f, "text/plain")}
                                lt = fname.split("_")[1].split(".")[0]
                                params3 = {"log_type": lt, "enrich_geo": False}
                                with st.spinner(f"Analyzing {fname}…"):
                                    try:
                                        r = requests.post(
                                            f"{API_BASE}/logs/upload",
                                            files=files,
                                            params=params3,
                                            timeout=30,
                                        )
                                        result = r.json()
                                        if r.status_code == 200:
                                            st.success(
                                                f"✅ Parsed **{result['lines_parsed']}** lines | "
                                                f"**{result['alerts_generated']}** alerts generated"
                                            )
                                        else:
                                            st.error(f"Error: {result}")
                                    except Exception as e:
                                        st.error(f"Request failed: {e}")
                        else:
                            st.warning(f"Sample file not found: {sample_path}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: REPORTS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📈 Reports":
    render_hero(
        "Reports, Exports & Live Stream",
        "Download SOC audit reports in CSV/PDF or inspect real-time SSE telemetry",
        online=api_online,
        chip_text="EXPORT & STREAM" if api_online else "OFFLINE",
        chip_warn=not api_online,
    )

    if not api_online:
        st.warning("Backend API is offline.")
    else:
        r1, r2 = st.columns(2)

        with r1:
            with st.container(border=True):
                st.markdown("#### 🚨 Security Alert Reports")
                st.caption("Download generated security alerts for incident reporting.")
                st.link_button("⬇️ Download Alerts (CSV)", f"{API_BASE}/reports/alerts/csv", use_container_width=True)
                st.link_button("📄 Download Alerts (PDF)", f"{API_BASE}/reports/alerts/pdf", use_container_width=True)

        with r2:
            with st.container(border=True):
                st.markdown("#### 📋 Normalized Log Exports")
                st.caption("Download normalized log records (up to 5,000 recent entries).")
                st.link_button("⬇️ Download Logs (CSV)", f"{API_BASE}/reports/logs/csv", use_container_width=True)
                st.link_button("📚 Open Interactive API Docs", f"{API_BASE}/docs", use_container_width=True)

        with st.container(border=True):
            st.markdown("#### 📡 Live SSE Log Stream Preview")
            if st.button("▶ Start Live Stream"):
                placeholder = st.empty()
                try:
                    url = f"{API_BASE}/logs/stream"
                    lines = []
                    with urllib.request.urlopen(url, timeout=10) as resp:
                        for raw in resp:
                            line = raw.decode("utf-8").strip()
                            if line.startswith("data:"):
                                try:
                                    payload = json.loads(line[5:])
                                    if payload.get("event") == "end":
                                        break
                                    lines.append(
                                        f"{payload.get('timestamp', '')[:19]} | "
                                        f"{payload.get('source_ip', ''):>15} | "
                                        f"{payload.get('action', ''):>8} | "
                                        f"{payload.get('status', ''):>3}"
                                    )
                                    placeholder.code("\n".join(lines[-20:]), language="")
                                except Exception:
                                    pass
                except Exception as e:
                    st.warning(f"Stream unavailable: {e}")


# ── Auto-refresh at end so page renders completely first ──────────────────────
if auto_refresh:
    time.sleep(30)
    st.rerun()