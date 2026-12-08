"""
frontend/dashboard.py - SOC Dashboard with Cybersecurity Backdrop & Animations.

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

# ── Cybersecurity Backdrop + Smooth Animations──
st.markdown(
    """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');

  html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #e6edf3;
    cursor: default;
  }

  a, button, [role="tab"], [data-testid="stExpander"] summary, select, input[type="checkbox"] {
    cursor: pointer;
  }

  /* Subtle Cybersecurity Grid + Ambient Threat Glow Backdrop */
  .stApp, [data-testid="stAppViewContainer"] {
    background-color: #070b12;
    background-image:
      radial-gradient(circle at 12% 8%, rgba(56, 189, 248, 0.11), transparent 38%),
      radial-gradient(circle at 88% 14%, rgba(16, 185, 129, 0.08), transparent 40%),
      radial-gradient(circle at 50% 95%, rgba(99, 102, 241, 0.07), transparent 45%),
      linear-gradient(to right, rgba(56, 189, 248, 0.045) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(56, 189, 248, 0.045) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px, 36px 36px;
    animation: grid-drift 28s linear infinite;
  }

  @keyframes grid-drift {
    0% {
      background-position: 0% 0%, 0% 0%, 0% 0%, 0px 0px, 0px 0px;
    }
    50% {
      background-position: 2% 2%, -2% 1%, 0% -2%, 18px 18px, 18px 18px;
    }
    100% {
      background-position: 0% 0%, 0% 0%, 0% 0%, 36px 36px, 36px 36px;
    }
  }

  @keyframes fade-slide-up {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @keyframes status-pulse {
    0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.65); }
    70% { box-shadow: 0 0 0 9px rgba(16, 185, 129, 0); }
    100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
  }

  @keyframes scan-sweep {
    0% { transform: translateX(-120%); opacity: 0; }
    20% { opacity: 0.75; }
    80% { opacity: 0.75; }
    100% { transform: translateX(220%); opacity: 0; }
  }

  @keyframes shield-bob {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-3px); }
  }

  .shield-anim {
    display: inline-block;
    animation: shield-bob 3s ease-in-out infinite;
    transition: transform 0.25s ease;
  }
  .shield-anim:hover {
    transform: scale(1.15);
  }

  /* Sidebar */
  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b101b 0%, #080c14 100%);
    border-right: 1px solid #1c273b;
  }
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.55rem;
  }
  [data-testid="stSidebar"] [data-testid="stAlert"] {
    padding: 0.45rem 0.75rem;
    border-radius: 8px;
    margin: 0;
    min-height: 38px;
    display: flex;
    align-items: center;
  }
  [data-testid="stSidebar"] [data-testid="stAlert"] p {
    font-size: 0.82rem;
    font-weight: 600;
    margin: 0;
  }
  .sidebar-meta {
    background-color: rgba(15, 23, 42, 0.75);
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 0.7rem 0.85rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #94a3b8;
    line-height: 1.65;
  }

  /* Header Banner with Subtle Telemetry Scanline */
  .soc-header {
    position: relative;
    overflow: hidden;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    background: linear-gradient(180deg, rgba(16, 25, 41, 0.92) 0%, rgba(11, 17, 29, 0.92) 100%);
    border: 1px solid #223047;
    border-radius: 12px;
    padding: 1.05rem 1.35rem;
    margin-bottom: 0.95rem;
    animation: fade-slide-up 0.45s ease-out;
  }
  .soc-header::after {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    width: 45%;
    height: 2px;
    background: linear-gradient(90deg, transparent, #38bdf8, #10b981, transparent);
    animation: scan-sweep 5.5s ease-in-out infinite;
    pointer-events: none;
  }
  .soc-header-left {
    display: flex;
    align-items: center;
    gap: 0.85rem;
  }
  .soc-title {
    font-size: 1.45rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #f8fafc;
    margin: 0;
    line-height: 1.2;
  }
  .soc-subtitle {
    font-size: 0.84rem;
    color: #94a3b8;
    margin-top: 0.2rem;
  }
  .status-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #10b981;
    animation: status-pulse 2.2s infinite;
    flex-shrink: 0;
  }
  .status-dot.off {
    background: #ef4444;
    animation: none;
    box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.18);
  }
  .header-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 700;
    padding: 0.36rem 0.8rem;
    border-radius: 999px;
    letter-spacing: 0.03em;
  }
  .pill-ok {
    background: rgba(16, 185, 129, 0.12);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.35);
  }
  .pill-alert {
    background: rgba(239, 68, 68, 0.14);
    color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.4);
  }

  /* Segmented Tab Bar */
  [data-testid="stTabs"] [role="tablist"] {
    gap: 0.45rem;
    background-color: rgba(13, 19, 31, 0.88);
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 0.32rem;
    margin-bottom: 1rem;
  }
  [data-testid="stTabs"] button[role="tab"] {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    color: #94a3b8;
    font-weight: 600;
    font-size: 0.86rem;
    padding: 0.45rem 0.95rem;
    height: auto;
    transition: background-color 0.18s ease, color 0.18s ease, border-color 0.18s ease;
  }
  [data-testid="stTabs"] button[role="tab"]:hover {
    color: #f1f5f9;
    background-color: #162033;
  }
  [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    background-color: #19263d;
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.35);
  }
  [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    display: none;
  }

  /* KPI Cards */
  .kpi-card {
    background-color: rgba(16, 23, 38, 0.9);
    border: 1px solid #1f293d;
    border-top: 3px solid var(--k-accent, #38bdf8);
    border-radius: 10px;
    padding: 0.95rem 1.1rem;
    animation: fade-slide-up 0.45s ease-out;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }
  .kpi-card:hover {
    transform: translateY(-3px);
    border-color: #334155;
  }
  .kpi-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94a3b8;
  }
  .kpi-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.85rem;
    font-weight: 700;
    color: #f8fafc;
    margin: 0.2rem 0 0.1rem 0;
    line-height: 1.15;
  }
  .kpi-sub {
    font-size: 0.75rem;
    color: #64748b;
  }

  /* Panel Containers */
  [data-testid="stVerticalBlockBorderWrapper"] {
    background-color: rgba(16, 23, 38, 0.88);
    border: 1px solid #1f293d !important;
    border-radius: 10px !important;
    padding: 0.45rem 0.75rem;
    margin-bottom: 0.75rem;
    animation: fade-slide-up 0.5s ease-out;
    transition: border-color 0.2s ease;
  }
  [data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: #2c3b57 !important;
  }

  /* Balanced Empty State Box Inside Chart Panels */
  .chart-empty {
    height: 230px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    background-color: rgba(11, 17, 29, 0.65);
    border: 1px dashed #25324a;
    border-radius: 8px;
    padding: 1rem;
    color: #8b949e;
    font-size: 0.84rem;
    gap: 0.3rem;
  }
  .chart-empty strong {
    color: #cbd5e1;
    font-size: 0.88rem;
  }

  /* Alert Feed Cards */
  .alert-item {
    background-color: rgba(12, 18, 30, 0.92);
    border: 1px solid #1e293b;
    border-left: 3px solid #64748b;
    border-radius: 8px;
    padding: 0.8rem 1.05rem;
    margin-bottom: 0.6rem;
    transition: transform 0.18s ease, border-color 0.18s ease;
  }
  .alert-item:hover {
    transform: translateX(3px);
    border-color: #334155;
  }
  .alert-item.high { border-left-color: #ef4444; }
  .alert-item.medium { border-left-color: #f59e0b; }
  .alert-item.low { border-left-color: #10b981; }

  .sev-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 5px;
  }
  .sev-high { background: rgba(239, 68, 68, 0.16); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.38); }
  .sev-medium { background: rgba(245, 158, 11, 0.16); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.38); }
  .sev-low { background: rgba(16, 185, 129, 0.16); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.38); }

  /* Threat Intel Reputation Badges */
  .rep-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 5px;
    border: 1px solid #334155;
    background-color: #162033;
    color: #cbd5e1;
    display: inline-block;
  }
  .rep-malicious {
    border-color: rgba(239, 68, 68, 0.45);
    background-color: rgba(239, 68, 68, 0.16);
    color: #fca5a5;
  }
  .rep-suspicious {
    border-color: rgba(245, 158, 11, 0.45);
    background-color: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
  }
  .rep-internal_or_bogon {
    border-color: rgba(56, 189, 248, 0.4);
    background-color: rgba(56, 189, 248, 0.14);
    color: #7dd3fc;
  }
  .rep-public_unlisted {
    border-color: rgba(16, 185, 129, 0.38);
    background-color: rgba(16, 185, 129, 0.13);
    color: #6ee7b7;
  }

  /* Buttons */
  .stButton > button {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid rgba(147, 197, 253, 0.2);
    border-radius: 8px;
    font-weight: 600;
    min-height: 38px;
    transition: background-color 0.18s ease, transform 0.15s ease;
  }
  .stButton > button:hover {
    background-color: #1d4ed8;
    border-color: rgba(147, 197, 253, 0.38);
    transform: translateY(-1px);
  }

  /* Tactile Tap / Press Feedback */
  @keyframes tap-ring {
    0% {
      opacity: 0.45;
      transform: scale(0.96);
    }
    100% {
      opacity: 0;
      transform: scale(1.04);
    }
  }

  .stButton > button:active,
  [data-testid="stTabs"] button[role="tab"]:active,
  [data-testid="stExpander"] summary:active {
    transform: scale(0.97) !important;
    transition: transform 0.08s ease !important;
  }

  .kpi-card,
  .alert-item,
  [data-testid="stVerticalBlockBorderWrapper"] {
    position: relative;
    -webkit-tap-highlight-color: rgba(56, 189, 248, 0.16);
  }

  .kpi-card:active,
  .alert-item:active {
    transform: scale(0.985) !important;
    border-color: #38bdf8 !important;
    transition: transform 0.09s ease, border-color 0.09s ease !important;
  }

  .kpi-card:active::after {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 11px;
    border: 1.5px solid rgba(56, 189, 248, 0.55);
    pointer-events: none;
    animation: tap-ring 0.35s ease-out forwards;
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


def render_header(title: str, subtitle: str, online: bool, badge_text: str, is_alert: bool = False) -> None:
    dot_cls = "status-dot" if online else "status-dot off"
    pill_cls = "header-pill pill-alert" if is_alert else "header-pill pill-ok"
    st.markdown(
        f"""
        <div class="soc-header">
          <div class="soc-header-left">
            <div class="{dot_cls}"></div>
            <div>
              <div class="soc-title"><span class="shield-anim">🛡️</span> {title}</div>
              <div class="soc-subtitle">{subtitle}</div>
            </div>
          </div>
          <div class="{pill_cls}">{badge_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi(label: str, value: str, sub: str, accent: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card" style="--k-accent: {accent};">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value">{value}</div>
          <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_chart(heading: str, detail: str) -> None:
    st.markdown(
        f"""
        <div class="chart-empty">
          <strong>{heading}</strong>
          <span>{detail}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_rep_badge(intel: dict | None) -> str:
    data = intel or {}
    rep = (data.get("reputation") or "unknown").strip().lower()
    safe_cls = rep if rep in {
        "malicious",
        "suspicious",
        "internal_or_bogon",
        "public_unlisted",
    } else ""
    label = rep.replace("_", " ").upper()
    return f'<span class="rep-badge rep-{safe_cls}">{label}</span>'


def style_chart(fig: go.Figure, height: int = 240, show_legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        showlegend=show_legend,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0", family="Inter, sans-serif", size=11),
        margin=dict(l=8, r=8, t=12, b=8),
        legend=dict(
            bgcolor="#111827",
            bordercolor="#1f293d",
            borderwidth=1,
            font=dict(size=10),
        ),
    )
    fig.update_xaxes(gridcolor="#1e293b", zeroline=False)
    fig.update_yaxes(gridcolor="#1e293b", zeroline=False)
    return fig


# ── Sidebar ───────────────────────────────────────────────────────────────────

health = api_get("/health")
api_online = bool(health)

alert_summary = api_get("/alerts/summary") or {} if api_online else {}
log_stats = api_get("/logs/stats") or {} if api_online else {}

total_alerts = alert_summary.get("total", 0)
unresolved = alert_summary.get("unresolved", 0)
by_sev = alert_summary.get("by_severity", {})
total_logs = log_stats.get("total_entries", 0)

with st.sidebar:
    st.markdown("### <span class='shield-anim'>🛡️</span> Hawkeye SOC", unsafe_allow_html=True)
    st.caption("Security Operations & Log Telemetry")
    st.divider()

    col_status, col_refresh = st.columns([1.35, 1], vertical_alignment="center")
    with col_status:
        if api_online:
            st.success("API Online")
        else:
            st.error("API Offline")
    with col_refresh:
        if st.button("Refresh", use_container_width=True):
            st.rerun()

    if not api_online:
        st.caption("Start backend:\n`python -m uvicorn backend.main:app --reload`")

    st.divider()
    auto_refresh = st.toggle("Auto-Refresh (30s)", value=False)
    st.markdown(
        f"""
        <div class="sidebar-meta">
          <div><b>ENDPOINT</b> : {API_BASE.replace("http://", "")}</div>
          <div><b>INGESTED</b> : {total_logs:,} logs</div>
          <div><b>OPEN ALTS</b> : {unresolved:,} active</div>
          <div><b>LAST SYNC</b> : {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Header & Navigation Tabs ────────────────────────────────────────────────

render_header(
    "Hawkeye Security Operations Center",
    "Log ingestion, rule correlation, and anomaly detection overview",
    online=api_online,
    badge_text=f"{unresolved} UNRESOLVED ALERTS" if unresolved else "SYSTEM NOMINAL",
    is_alert=(not api_online) or (unresolved > 0),
)

tab_dash, tab_alerts, tab_logs, tab_upload, tab_reports = st.tabs(
    [
        "📊 Overview",
        f"🚨 Alerts ({total_alerts})",
        "📋 Log Explorer",
        "📤 Upload Logs",
        "📈 Reports",
    ]
)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

with tab_dash:
    if not api_online:
        st.warning("Backend API is offline. Start Uvicorn on port 8000 to view telemetry.")
    else:
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1:
            render_kpi("Total Logs", f"{total_logs:,}", "Normalized events", "#38bdf8")
        with k2:
            render_kpi("Total Alerts", f"{total_alerts:,}", f"{unresolved} unresolved", "#818cf8")
        with k3:
            render_kpi("High Severity", f"{by_sev.get('HIGH', 0)}", "Immediate triage", "#ef4444")
        with k4:
            render_kpi("Medium Severity", f"{by_sev.get('MEDIUM', 0)}", "Investigate soon", "#f59e0b")
        with k5:
            render_kpi("Low Severity", f"{by_sev.get('LOW', 0)}", "Low / info", "#10b981")

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

        c_left, c_right = st.columns(2)

        with c_left:
            with st.container(border=True):
                st.markdown("#### 🔥 Alerts by Type")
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
                    style_chart(fig, height=240, show_legend=False)
                    fig.update_coloraxes(showscale=False)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    render_empty_chart(
                        "No Alert Detections Yet",
                        "Upload log files in Upload Logs to trigger rule & ML rules.",
                    )

        with c_right:
            with st.container(border=True):
                st.markdown("#### 🌐 Top Source IPs")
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
                        color_continuous_scale=["#38bdf8", "#818cf8"],
                    )
                    style_chart(fig2, height=240, show_legend=False)
                    fig2.update_coloraxes(showscale=False)
                    st.plotly_chart(fig2, use_container_width=True)
                else:
                    render_empty_chart(
                        "No Source IP Telemetry",
                        "Ingest Apache, SSH, or Syslog data to rank active hosts.",
                    )

        d1, d2, d3 = st.columns(3)

        with d1:
            with st.container(border=True):
                st.markdown("#### 🎯 Severity Mix")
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
                    style_chart(fig_sev, height=230, show_legend=True)
                    st.plotly_chart(fig_sev, use_container_width=True)
                else:
                    render_empty_chart(
                        "Awaiting Severity Data",
                        "Severity mix populates automatically once alerts are raised.",
                    )

        with d2:
            with st.container(border=True):
                st.markdown("#### 📡 HTTP Status")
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
                    style_chart(fig3, height=230, show_legend=True)
                    st.plotly_chart(fig3, use_container_width=True)
                else:
                    render_empty_chart(
                        "No HTTP Status Metrics",
                        "Upload web server logs to inspect response code ratios.",
                    )

        with d3:
            with st.container(border=True):
                st.markdown("#### 🧠 Engine Split")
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
                    style_chart(fig4, height=230, show_legend=True)
                    st.plotly_chart(fig4, use_container_width=True)
                else:
                    render_empty_chart(
                        "No Engine Split Data",
                        "Compares rule-based vs. anomaly detections once alerts exist.",
                    )

        with st.container(border=True):
            st.markdown("#### 🚨 Recent Alerts")
            recent = alert_summary.get("recent_alerts", [])
            if recent:
                for a in recent:
                    sev = a.get("severity", "LOW")
                    cls = sev.lower()
                    ts = a.get("timestamp", "")[:16].replace("T", " ")
                    st.markdown(
                        f"""
                        <div class="alert-item {cls}">
                          <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div>
                              <span class="sev-badge sev-{cls}">{sev}</span>
                              <strong style="margin-left:8px; color:#f8fafc;">{a.get('alert_type')}</strong>
                            </div>
                            <span style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#94a3b8;">{ts}</span>
                          </div>
                          <div style="font-size:0.8rem; color:#94a3b8; margin-top:0.25rem;">
                            IP: <code style="color:#7dd3fc;">{a.get('source_ip')}</code> &bull;
                            Score: <strong style="color:#38bdf8;">{a.get('risk_score', 0):.1f}</strong>
                          </div>
                          <div style="font-size:0.83rem; color:#cbd5e1; margin-top:0.15rem;">{a.get('description', '')[:160]}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No alerts yet. Open **Upload Logs** to ingest a log file.")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2: ALERTS
# ══════════════════════════════════════════════════════════════════════════════

with tab_alerts:
    if not api_online:
        st.warning("Backend API is offline.")
    else:
        with st.container(border=True):
            f1, f2, f3, f4 = st.columns(4)
            with f1:
                sev_filter = st.selectbox("Severity", ["All", "HIGH", "MEDIUM", "LOW"])
            with f2:
                res_filter = st.selectbox("Status", ["All", "Unresolved", "Resolved"])
            with f3:
                rep_filter = st.selectbox(
                    "Reputation",
                    ["All", "malicious", "suspicious", "internal_or_bogon", "public_unlisted"],
                )
            with f4:
                ip_filter = st.text_input("Source IP filter", placeholder="e.g. 192.168.1.10")

        params = {"limit": 200}
        if sev_filter != "All":
            params["severity"] = sev_filter
        if res_filter == "Resolved":
            params["resolved"] = True
        if res_filter == "Unresolved":
            params["resolved"] = False
        if rep_filter != "All":
            params["reputation"] = rep_filter
        if ip_filter:
            params["source_ip"] = ip_filter

        data = api_get("/alerts/", params) or {}
        alerts = data.get("alerts", [])
        st.caption(f"Showing **{len(alerts)}** of **{data.get('total', 0)}** alerts")

        if alerts:
            for a in alerts:
                sev = a.get("severity", "LOW")
                ts = a.get("timestamp", "")[:19].replace("T", " ")
                res_icon = "✅" if a.get("resolved") else "🔴"
                intel = a.get("intel") or {}
                tags = intel.get("tags") or []
                reason = intel.get("reason") or "No threat intel details"

                with st.expander(f"{res_icon} [{sev}] {a.get('alert_type')} — {a.get('source_ip')} — {ts}"):
                    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2], vertical_alignment="center")
                    c1.metric("Risk Score", f"{a.get('risk_score', 0):.1f}")
                    c2.metric("Engine", a.get("engine", "—"))
                    c3.metric("Country", a.get("country") or "N/A")
                    with c4:
                        if not a.get("resolved"):
                            if st.button(f"Resolve #{a['id']}", key=f"res_{a['id']}", use_container_width=True):
                                requests.patch(f"{API_BASE}/alerts/{a['id']}/resolve", timeout=5)
                                st.success("Alert resolved.")
                                st.rerun()
                        else:
                            st.success("Resolved")

                    tags_html = ""
                    if tags:
                        tags_html = (
                            " &bull; <span style='font-family:\"JetBrains Mono\",monospace; font-size:0.75rem; color:#94a3b8;'>"
                            + ", ".join(str(t) for t in tags)
                            + "</span>"
                        )

                    st.markdown(
                        f"""
                        <div style="margin: 0.45rem 0 0.6rem 0; font-size: 0.84rem; color: #cbd5e1;">
                          <strong>Reputation:</strong>
                          {render_rep_badge(intel)}
                          <span style="margin-left: 8px; color: #94a3b8;">{reason}</span>
                          {tags_html}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Description:** {a.get('description')}")
        else:
            st.info("No alerts match your filters.")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: LOG EXPLORER
# ══════════════════════════════════════════════════════════════════════════════

with tab_logs:
    if not api_online:
        st.warning("Backend API is offline.")
    else:
        with st.container(border=True):
            l1, l2, l3 = st.columns(3)
            with l1:
                type_filter = st.selectbox("Log Type", ["All", "apache", "ssh", "syslog"])
            with l2:
                ip_filter2 = st.text_input("Source IP", key="log_ip_filter")
            with l3:
                limit2 = st.slider("Rows to fetch", 20, 500, 100)

        params2 = {"limit": limit2}
        if type_filter != "All":
            params2["log_type"] = type_filter
        if ip_filter2:
            params2["source_ip"] = ip_filter2

        data2 = api_get("/logs/", params2) or {}
        entries = data2.get("entries", [])
        st.caption(f"Displaying **{len(entries)}** of **{data2.get('total', 0)}** entries")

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

            st.dataframe(styled_df, use_container_width=True, height=450)

            if "timestamp" in df.columns and "log_type" in df.columns:
                with st.container(border=True):
                    st.markdown("#### 📅 Log Timeline")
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
                        style_chart(fig_t, height=260, show_legend=True)
                        st.plotly_chart(fig_t, use_container_width=True)
        else:
            st.info("No log entries found. Upload a log file first.")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4: UPLOAD LOGS
# ══════════════════════════════════════════════════════════════════════════════

with tab_upload:
    if not api_online:
        st.error("Cannot upload logs while the Backend API is offline.")
    else:
        col_up, col_sample = st.columns([1.3, 1])

        with col_up:
            with st.container(border=True):
                st.markdown("#### 📤 Upload Log File")
                uploaded = st.file_uploader(
                    "Drop an Apache, SSH, or Syslog file (.log, .txt, .gz)",
                    type=["log", "txt", "gz"],
                    accept_multiple_files=False,
                )
                u1, u2 = st.columns(2, vertical_alignment="bottom")
                with u1:
                    log_type_hint = st.selectbox("Log Type", ["Auto", "apache", "ssh", "syslog"])
                with u2:
                    enrich_geo = st.checkbox("GeoIP Enrichment", value=False)

                if uploaded:
                    params4 = {"enrich_geo": enrich_geo}
                    if log_type_hint != "Auto":
                        params4["log_type"] = log_type_hint

                    if st.button("🔍 Analyze File", use_container_width=True):
                        with st.spinner("Parsing and running detection engines…"):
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
                                    st.success("Analysis complete.")
                                    m1, m2, m3, m4 = st.columns(4)
                                    m1.metric("Lines Parsed", result.get("lines_parsed"))
                                    m2.metric("Entries Saved", result.get("entries_saved"))
                                    m3.metric("Alerts", result.get("alerts_generated"))
                                    m4.metric("Log Type", result.get("log_type"))
                                else:
                                    st.error(f"Analysis failed: {result}")
                            except Exception as e:
                                st.error(f"Upload failed: {e}")

        with col_sample:
            with st.container(border=True):
                st.markdown("#### ⚡ Sample Datasets")
                for fname, label in [
                    ("sample_apache.log", "🌐 Apache Logs"),
                    ("sample_ssh.log", "🔑 SSH Logs"),
                    ("sample_syslog.log", "⚙️ Syslog"),
                ]:
                    if st.button(label, key=f"sample_{fname}", use_container_width=True):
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
                                                f"Parsed **{result['lines_parsed']}** lines • "
                                                f"**{result['alerts_generated']}** alerts generated"
                                            )
                                        else:
                                            st.error(f"Error: {result}")
                                    except Exception as e:
                                        st.error(f"Request failed: {e}")
                        else:
                            st.warning(f"Sample file not found: {sample_path}")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5: REPORTS
# ══════════════════════════════════════════════════════════════════════════════

with tab_reports:
    if not api_online:
        st.warning("Backend API is offline.")
    else:
        r1, r2 = st.columns(2)
        with r1:
            with st.container(border=True):
                st.markdown("#### 📥 Export Alerts")
                st.link_button("⬇️ Download Alerts CSV", f"{API_BASE}/reports/alerts/csv", use_container_width=True)
                st.link_button("⬇️ Download Alerts PDF", f"{API_BASE}/reports/alerts/pdf", use_container_width=True)

        with r2:
            with st.container(border=True):
                st.markdown("#### 📥 Export Logs & Docs")
                st.link_button("⬇️ Download Logs CSV", f"{API_BASE}/reports/logs/csv", use_container_width=True)
                st.link_button("📚 Open Swagger API Docs", f"{API_BASE}/docs", use_container_width=True)

        with st.container(border=True):
            st.markdown("#### 📡 Live Log Stream")
            if st.button("▶ Start Stream Preview"):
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


# ── Auto-refresh at bottom ────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(30)
    st.rerun()