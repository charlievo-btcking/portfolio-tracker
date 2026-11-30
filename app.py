"""
Charlie Vo's Portfolio Tracker — Vy's Investment Dashboard
Live prices: yfinance (stocks/ETFs) + CoinGecko (crypto)
USD + CAD dual display | IBKR-style inputs in USD
"""

import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
import os
import uuid
from datetime import datetime, timezone
import time
import gspread
from google.oauth2.service_account import Credentials

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Charlie Vo's Portfolio Tracker",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}

.main { background: #0a0a0a; }

/* Metric cards */
.metric-card {
    background: #1a1a1a;
    border: 1px solid #333333;
    border-radius: 16px;
    padding: 24px 28px;
    flex: 1;
    height: 100%;
    min-height: 140px;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    box-sizing: border-box;
}
.metric-label {
    font-size: 11px;
    color: #f7931a;
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-bottom: 6px;
    font-family: 'IBM Plex Mono', monospace;
}
.metric-value-usd {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 28px;
    font-weight: 700;
    color: #ffffff;
    margin: 4px 0 2px;
}
.metric-value-cad {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 13px;
    color: #cccccc;
    margin-top: 2px;
}

/* Table styling */
.holdings-table {
    background: #1a1a1a;
    border: 1px solid #333333;
    border-radius: 12px;
    overflow: hidden;
}

.update-time {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 11px;
    color: #666666;
    text-align: right;
    margin-top: 8px;
}
.section-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 13px;
    color: #f7931a;
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 1px solid #333333;
}

/* Descendant selector (not ">") + !important so this reliably wins over
   Streamlit's own button defaults regardless of how deep the <button> is
   nested inside div.stButton in the installed Streamlit version (e.g. a
   button rendered with help= text gets an extra wrapper). Every button in
   the main area — including the privacy eye toggle — goes through this
   one rule so they always render as a matched pair. */
.stButton button {
    background: linear-gradient(135deg, #2a2a2a, #1a1a1a) !important;
    color: #f7931a !important;
    border: 1px solid #333333 !important;
    border-radius: 8px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 12px !important;
    letter-spacing: 0.5px !important;
    padding: 8px 20px !important;
    transition: all 0.2s !important;
}
.stButton button:hover {
    border-color: #f7931a !important;
    color: #ffd700 !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #0f0f0f !important;
    border-right: 1px solid #1e1e1e;
}

[data-testid="stSidebar"] h2 {
    color: #f7931a !important;
    font-size: 13px !important;
    text-transform: uppercase;
    letter-spacing: 2px;
    padding-bottom: 12px;
    margin-bottom: 16px;
}
[data-testid="stSidebar"] h3 {
    color: #888888 !important;
    font-size: 10px !important;
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-top: 20px;
    margin-bottom: 8px;
}
[data-testid="stSidebar"] [data-testid="stExpander"] {
    background: #1a1a1a !important;
    border: 1px solid #2a2a2a !important;
    border-radius: 8px !important;
    margin-bottom: 6px !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
    color: #e0e0e0 !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    padding: 10px 14px !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
    background: #222222 !important;
    border-radius: 8px;
}
[data-testid="stSidebar"] label {
    color: #666666 !important;
    font-size: 10px !important;
    text-transform: uppercase;
    letter-spacing: 1px;
}
[data-testid="stSidebar"] input {
    background: #111111 !important;
    border: 1px solid #333333 !important;
    color: #e0e0e0 !important;
    border-radius: 6px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 12px !important;
}
[data-testid="stSidebar"] input:focus {
    border-color: #f7931a !important;
    box-shadow: 0 0 0 2px rgba(247,147,26,0.15) !important;
}
[data-testid="stSidebar"] button {
    background: #1a1a1a !important;
    border: 1px solid #333333 !important;
    color: #f7931a !important;
    border-radius: 6px !important;
    font-size: 11px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    width: 100%;
}
[data-testid="stSidebar"] button:hover {
    border-color: #f7931a !important;
    background: rgba(247,147,26,0.08) !important;
}
[data-testid="stSidebar"] hr {
    border-color: #1e1e1e !important;
    margin: 16px 0 !important;
}
/* Streamlit's selectbox is now built on react-aria's ComboBox (not the old
   BaseWeb Select this rule was originally written for) — the visible box
   is a `div[role="group"]`, and the selected-value text lives in a plain
   `<input role="combobox">` inside it, NOT a direct child `div` of
   [data-testid="stSelectbox"] (that old selector matches nothing now, so
   the box silently fell back to Streamlit's unstyled white default).
   Verified in a real browser: the combobox `<button>` (the dropdown
   toggle) claims nearly the whole row by default, so flex-shrink was
   squeezing the input down to ~18px — just wide enough to render nothing
   before the text got clipped by its own padding. Giving the button a
   fixed small width frees the rest of the row for the input to grow into. */
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[role="group"] {
    background: #111111 !important;
    border: 1px solid #333333 !important;
    border-radius: 6px !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] input[role="combobox"] {
    background: transparent !important;
    color: #e0e0e0 !important;
    flex: 1 1 auto !important;
    width: auto !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] button {
    flex: 0 0 auto !important;
    width: 2rem !important;
    color: #888888 !important;
    background: transparent !important;
}
[data-testid="stSidebar"] [data-testid="stTabs"] button {
    color: #888 !important;
    font-size: 11px !important;
    border: none !important;
    background: transparent !important;
}
[data-testid="stSidebar"] [data-testid="stTabs"] button[aria-selected="true"] {
    color: #f7931a !important;
    border-bottom: 2px solid #f7931a !important;
    background: transparent !important;
}
[data-testid="stSidebar"] [data-testid="stSuccess"] {
    background: rgba(0,212,170,0.1) !important;
    border: 1px solid rgba(0,212,170,0.3) !important;
    color: #00d4aa !important;
    border-radius: 6px !important;
}
/* Collapse iframe container margins */
[data-testid="stIFrame"] {
    display: block !important;
    margin-bottom: 0 !important;
    padding-bottom: 0 !important;
}
div:has(> iframe) {
    margin-bottom: 0 !important;
    padding-bottom: 0 !important;
}
.element-container:has(iframe) {
    margin-bottom: 0 !important;
    padding-bottom: 0 !important;
}
</style>
""", unsafe_allow_html=True)

# ─── Constants ───────────────────────────────────────────────────────────────
PORTFOLIO_FILE = "portfolio.json"
# A real browser User-Agent for every CoinGecko call — Streamlit Cloud's
# free tier shares egress IPs across many apps, and CoinGecko's free
# ANONYMOUS API rate-limits by IP, not by app. Verified directly (curl
# looping api.coingecko.com/api/v3/global from this dev machine): even a
# single machine hits HTTP 429 after ~5 calls — CoinGecko's anonymous
# limit is roughly that tight. Streamlit Cloud's egress IP is shared
# across many unrelated apps' traffic at once, so that shared quota is
# realistically ALREADY spent before this app's own request goes out —
# no amount of retry/timeout/header tuning on our side fixes an
# already-exhausted IP-level quota, since none of it is IP-specific to us.
#
# A free CoinGecko "Demo" API key fixes this properly: it's a personal
# key with its OWN quota (100 calls/min, 10k/month, per CoinGecko's docs
# — https://docs.coingecko.com/v3.0.1/reference/authentication), separate
# from whatever anonymous traffic is also leaving the same shared IP. Sign
# up free at https://www.coingecko.com/en/developers/dashboard, then add
# it as a Streamlit Cloud secret named COINGECKO_API_KEY (App settings →
# Secrets → `COINGECKO_API_KEY = "..."`) — never commit it to the repo.
# Falls back to the same anonymous behavior as before if no key is set.
try:
    _COINGECKO_API_KEY = st.secrets.get("COINGECKO_API_KEY")
except Exception:
    _COINGECKO_API_KEY = None
_COINGECKO_API_KEY = _COINGECKO_API_KEY or os.environ.get("COINGECKO_API_KEY")

COINGECKO_HEADERS = {
    "accept": "application/json",
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
}
if _COINGECKO_API_KEY:
    COINGECKO_HEADERS["x-cg-demo-api-key"] = _COINGECKO_API_KEY

# Finnhub — replaces Alpha Vantage as the per-ticker fundamentals fallback.
# Free tier: 60 calls/min, no published daily cap (Alpha Vantage's 25/day
# was the actual root cause of the repeated "table half blank" reports —
# a batch yfinance outage across 8-10 tickers burned that in one cycle).
# Same secrets/env pattern as COINGECKO_API_KEY: Streamlit Cloud secret
# named FINNHUB_API_KEY. No key set = fundamentals behave exactly as
# before (yfinance only, "_error"/last-known-good on failure).
try:
    _FINNHUB_API_KEY = st.secrets.get("FINNHUB_API_KEY")
except Exception:
    _FINNHUB_API_KEY = None
_FINNHUB_API_KEY = _FINNHUB_API_KEY or os.environ.get("FINNHUB_API_KEY")

KNOWN_STOCKS = {"MSFT", "NVDA", "AAPL", "TSLA", "META", "AMZN",
                "GOOGL", "GOOG", "AMD", "INTC", "CRM", "NFLX"}
KNOWN_ETFS   = {"GLD", "IAU", "GDX", "GDXJ", "SPY", "QQQ", "VTI",
                "IBIT", "ETHA", "SGOL", "UGL", "NUGT"}
# CoinGecko IDs for native crypto (NOT ETFs — those stay on yfinance)
COINGECKO_MAP = {
    "SOL":   "solana",
    "LINK":  "chainlink",
    "ENA":   "ethena",
    "WLD":   "worldcoin-wld",
    "ONDO":  "ondo-finance",
    "ROSE":  "oasis-network",
    "PENGU": "pudgy-penguins",
    "HYPE":  "hyperliquid",
}

# ─── Default portfolio ────────────────────────────────────────────────────────
DEFAULT_PORTFOLIO = {
    "holdings": [
        {"name": "MSFT",  "ticker": "MSFT",  "type": "stock",  "qty": 10,   "acb_usd": 380.0, "target_pct": 30.0, "target_pct_2": 25.0, "target_pct_3": 20.0, "fixed_pct": 0.0},
        {"name": "NVDA",  "ticker": "NVDA",  "type": "stock",  "qty": 10,   "acb_usd": 110.0, "target_pct": 25.0, "target_pct_2": 20.0, "target_pct_3": 15.0, "fixed_pct": 0.0},
        {"name": "IBIT",  "ticker": "IBIT",  "type": "etf",    "qty": 20,   "acb_usd": 45.0,  "target_pct": 10.0, "target_pct_2": 12.0, "target_pct_3": 15.0, "fixed_pct": 0.0},
        {"name": "ETHA",  "ticker": "ETHA",  "type": "etf",    "qty": 15,   "acb_usd": 20.0,  "target_pct": 5.0,  "target_pct_2": 7.0,  "target_pct_3": 10.0, "fixed_pct": 0.0},
        {"name": "LINK",  "ticker": "LINK",  "type": "crypto", "qty": 50,   "acb_usd": 12.0,  "target_pct": 5.0,  "target_pct_2": 6.0,  "target_pct_3": 8.0, "fixed_pct": 0.0},
        {"name": "SOL",   "ticker": "SOL",   "type": "crypto", "qty": 5,    "acb_usd": 130.0, "target_pct": 5.0,  "target_pct_2": 6.0,  "target_pct_3": 7.0, "fixed_pct": 0.0},
        {"name": "ENA",   "ticker": "ENA",   "type": "crypto", "qty": 100,  "acb_usd": 0.5,   "target_pct": 5.0,  "target_pct_2": 4.0,  "target_pct_3": 3.0, "fixed_pct": 0.0},
        {"name": "WLD",   "ticker": "WLD",   "type": "crypto", "qty": 50,   "acb_usd": 2.0,   "target_pct": 5.0,  "target_pct_2": 4.0,  "target_pct_3": 3.0, "fixed_pct": 0.0},
        {"name": "ONDO",  "ticker": "ONDO",  "type": "crypto", "qty": 200,  "acb_usd": 0.8,   "target_pct": 5.0,  "target_pct_2": 4.0,  "target_pct_3": 3.0, "fixed_pct": 0.0},
        {"name": "Cash",  "ticker": "CASH",  "type": "cash",   "qty": 3500, "acb_usd": 1.0,   "target_pct": 20.0, "target_pct_2": 18.0, "target_pct_3": 15.0, "fixed_pct": 0.0},
    ],
    "usd_cad_rate": 1.38
}

# ─── Privacy mode ──────────────────────────────────────────────────────────────
# Session-only display mask (st.session_state["privacy_mode"]) — never
# persisted, never touches portfolio.json/Google Sheet/snapshots, never
# changes a calculation. Every personal-figure string routes through mask();
# every color that would otherwise encode sign (green/red/etc.) routes
# through mask_color() so the color itself can't leak direction either.
PRIVACY_NEUTRAL = "#888888"


def is_privacy_on() -> bool:
    return bool(st.session_state.get("privacy_mode", False))


def mask(text) -> str:
    """Render as •••• when privacy mode is on, else the value as-is (str-coerced)."""
    return "••••" if is_privacy_on() else str(text)


def mask_color(color: str, neutral: str = PRIVACY_NEUTRAL) -> str:
    """Neutralize a sign-carrying color (green/red/etc.) when privacy mode is
    on, so masked figures can't leak positive/negative just from their color."""
    return neutral if is_privacy_on() else color


# ─── Persist portfolio ────────────────────────────────────────────────────────
def _load_and_fix_local() -> dict:
    """Load portfolio from local JSON and apply auto-corrections."""
    if os.path.exists(PORTFOLIO_FILE):
        try:
            with open(PORTFOLIO_FILE) as f:
                data = json.load(f)
            dirty = False
            for h in data.get("holdings", []):
                ticker = h.get("ticker", "").upper()
                cg_id = h.get("coingecko_id")
                if cg_id and ticker:
                    COINGECKO_MAP[ticker] = cg_id
                if ticker in KNOWN_STOCKS and h.get("type") != "stock":
                    h["type"] = "stock"
                    dirty = True
                elif ticker in KNOWN_ETFS and h.get("type") != "etf":
                    h["type"] = "etf"
                    dirty = True
            if "trades" not in data:
                data["trades"] = []
                dirty = True
            if dirty:
                with open(PORTFOLIO_FILE, "w") as f:
                    json.dump(data, f, indent=2)
            return data
        except Exception:
            pass
    return DEFAULT_PORTFOLIO.copy()


def load_from_gsheet() -> dict | None:
    """
    Load portfolio data FROM Google Sheets.
    Returns dict with holdings + trades + usd_cad_rate, or None if failed.
    """
    client = get_gsheet_client()
    if client is None:
        return None

    try:
        spreadsheet_id = st.secrets["sheets"]["spreadsheet_id"]
        sh = client.open_by_key(spreadsheet_id)
    except Exception:
        return None

    def _safe_float(val, default=0.0):
        """Parse value from GSheet safely — handles int/float/string."""
        if val is None or val == "":
            return default
        try:
            return float(str(val).strip().replace(",", ""))
        except (ValueError, TypeError):
            return default

    data = {"holdings": [], "trades": [], "usd_cad_rate": 1.38}

    # --- Load holdings ---
    try:
        records = sh.worksheet("holdings").get_all_records()
        # NOTE: a genuinely empty sheet (0 rows, read succeeded) falls
        # through and returns data["holdings"] == [] below — deliberately
        # NOT the same as returning None. load_portfolio() treats None as
        # "the read itself failed" (never safe to write back over the
        # Sheet) and an empty-but-successful read as "legitimately needs
        # first-time seeding" (safe to write). Conflating the two here used
        # to mean ANY transient API error (quota, timeout, auth hiccup)
        # looked identical to "first time setup" and silently overwrote the
        # real Sheet with stale/default local data — a real data-loss
        # incident this now prevents.
        for r in records:
            if not r.get("ticker"):
                continue
            holding = {
                "name":         str(r.get("name", r.get("ticker", ""))).strip(),
                "ticker":       str(r.get("ticker", "")).strip().upper(),
                "type":         str(r.get("type", "crypto")).strip(),
                "qty":          _safe_float(r.get("qty"), 0.0),
                "acb_usd":      _safe_float(r.get("acb_usd"), 0.0),
                "target_pct":   _safe_float(r.get("target_pct"), 0.0),
                "target_pct_2": _safe_float(r.get("target_pct_2"), 0.0),
                "target_pct_3": _safe_float(r.get("target_pct_3"), 0.0),
                "fixed_pct":    _safe_float(r.get("fixed_pct"), 0.0),
            }
            cg_id = str(r.get("coingecko_id", "")).strip()
            if cg_id:
                holding["coingecko_id"] = cg_id
                COINGECKO_MAP[holding["ticker"].upper()] = cg_id
            _split_through = str(r.get("split_adjusted_through", "")).strip()
            if _split_through:
                holding["split_adjusted_through"] = _split_through
            data["holdings"].append(holding)
    except Exception as e:
        st.warning(f"Failed to load holdings from Sheets: {e}")
        return None

    # --- Load trades ---
    try:
        trade_records = sh.worksheet("trades").get_all_records()
        for r in trade_records:
            if not r.get("id"):
                continue
            trade = {
                "id":           str(r.get("id", "")),
                "date":         str(r.get("date", "")),
                "ticker":       str(r.get("ticker", "")),
                "action":       str(r.get("action", "")),
                "qty":          float(r.get("qty", 0)),
                "price_usd":    float(r.get("price_usd", 0)),
                "total_usd":    float(r.get("total_usd", 0)),
                "fees_usd":     float(r.get("fees_usd", 0)),
                "notes":        str(r.get("notes", "")),
                "emotion":      str(r.get("emotion", "neutral")),
                "strategy":     str(r.get("strategy", "dca")),
                "realized_pnl": float(r["realized_pnl"]) if r.get("realized_pnl") not in ("", None) else None,
                "funding":      str(r.get("funding", "") or "cash"),
            }
            data["trades"].append(trade)
    except Exception:
        data["trades"] = []  # trades sheet might not exist yet

    # --- Load meta ---
    try:
        meta_records = sh.worksheet("meta").get_all_records()
        if meta_records:
            data["usd_cad_rate"]       = float(meta_records[0].get("usd_cad_rate", 1.38))
            data["realized_pnl_total"] = float(meta_records[0].get("realized_pnl_total", 0) or 0)
    except Exception:
        pass

    return data


TYPE_ORDER = {"stock": 0, "etf": 1, "crypto": 2, "cash": 3}


def sort_holdings(holdings: list) -> list:
    """Group holdings by asset type (stock > etf > crypto > cash).
    Within a group, sort by qty * acb_usd descending when available;
    otherwise the existing order is kept (stable sort)."""
    return sorted(
        holdings,
        key=lambda h: (
            TYPE_ORDER.get(h.get("type"), 2),
            -(float(h.get("qty") or 0) * float(h.get("acb_usd") or 0)),
        ),
    )


def prune_zero_holdings(holdings: list) -> list:
    """Drop holdings with qty <= 0 (fully sold / never bought).
    Cash is always kept, even at qty == 0, since it's a fixed row
    of the portfolio. Returns a new list; does not mutate input."""
    return [
        h for h in holdings
        if h.get("type") == "cash" or float(h.get("qty") or 0) > 0
    ]


def load_portfolio() -> dict:
    """
    Cloud: reads from GSheet ONCE per session, caches in session_state.
    Subsequent re-runs use the cached version — no extra API calls.
    Local: reads from local JSON only.
    """
    # Detect Cloud vs Local
    try:
        _ = st.secrets["sheets"]["spreadsheet_id"]
        is_cloud = True
    except Exception:
        is_cloud = False

    if not is_cloud:
        local_only = _load_and_fix_local()
        local_only["holdings"] = sort_holdings(local_only.get("holdings", []))
        return local_only

    # Cloud: use session_state cache to avoid repeated GSheet reads
    # Only force-reload if explicitly requested (after save operations)
    force_reload = st.session_state.pop("_gsheet_reload", False)

    if "portfolio_cache" in st.session_state and not force_reload:
        # Check if cache is stale (older than 5 minutes)
        cache_time = st.session_state.get("_cache_time", 0)
        if time.time() - cache_time < 300:  # 5 minutes
            st.session_state["portfolio_cache"]["holdings"] = sort_holdings(
                st.session_state["portfolio_cache"].get("holdings", [])
            )
            return st.session_state["portfolio_cache"]
        # Cache stale — force reload
        force_reload = True

    # First load or forced reload: read from GSheet
    gsheet_data = load_from_gsheet()

    if gsheet_data is not None and gsheet_data.get("holdings"):
        gsheet_data["holdings"] = sort_holdings(gsheet_data["holdings"])
        st.session_state["portfolio_cache"] = gsheet_data
        st.session_state["_cache_time"] = time.time()
        # Cache to local JSON as backup
        try:
            with open(PORTFOLIO_FILE, "w") as f:
                json.dump(gsheet_data, f, indent=2)
        except Exception:
            pass
        return gsheet_data

    if gsheet_data is not None:
        # Read SUCCEEDED and genuinely found 0 holdings rows — legitimate
        # first-time setup, safe to seed the Sheet from local/default data.
        local_data = _load_and_fix_local()
        local_data["holdings"] = sort_holdings(local_data.get("holdings", []))
        save_portfolio(local_data)
        st.session_state["portfolio_cache"] = local_data
        return local_data

    # gsheet_data is None: the READ ITSELF FAILED (auth/network/quota/API
    # error) — this must NEVER write back to the Sheet. Doing so used to
    # mean any transient Sheets API hiccup silently overwrote the user's
    # real portfolio with stale/default local data (a real data-loss
    # incident). Degrade to the best read-only data available instead:
    # this session's last good cache if we have one, else local JSON —
    # and never call save_portfolio() on it.
    st.error(
        "⚠️ Could not reach Google Sheets this time (network/quota/auth "
        "hiccup) — showing the last known data. Your real data on the "
        "Sheet has NOT been touched. Try again shortly."
    )
    if "portfolio_cache" in st.session_state:
        return st.session_state["portfolio_cache"]
    local_data = _load_and_fix_local()
    local_data["holdings"] = sort_holdings(local_data.get("holdings", []))
    return local_data


def get_gsheet_client():
    """Return an authenticated gspread client using Streamlit secrets, or None."""
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        return gspread.authorize(creds)
    except Exception:
        return None



def save_portfolio(data: dict):
    # Always save locally
    try:
        with open(PORTFOLIO_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass  # silently continue

    # Only sync to Google Sheets on Streamlit Cloud (secrets available)
    try:
        _ = st.secrets["sheets"]["spreadsheet_id"]
        has_secrets = True
    except Exception:
        has_secrets = False

    if not has_secrets:
        return  # Running locally — skip Google Sheets to avoid overwriting cloud data

    client = get_gsheet_client()
    if client is None:
        return  # silently skip

    sh = None
    for _attempt in range(3):
        try:
            spreadsheet_id = st.secrets["sheets"]["spreadsheet_id"]
            sh = client.open_by_key(spreadsheet_id)
            break
        except Exception as e:
            if "429" in str(e):
                time.sleep(2 ** _attempt)
            else:
                return  # silently skip
    if sh is None:
        return  # silently skip

    # Save holdings
    holdings = data.get("holdings", [])
    headers = ["name", "ticker", "type", "qty", "acb_usd",
               "target_pct", "target_pct_2", "target_pct_3",
               "fixed_pct", "coingecko_id", "split_adjusted_through"]
    rows = [headers]
    for h in holdings:
        rows.append([
            str(h.get("name", "")),
            str(h.get("ticker", "")),
            str(h.get("type", "")),
            float(h.get("qty", 0)),
            str(float(h.get("acb_usd", 0))),
            float(h.get("target_pct", 0)),
            float(h.get("target_pct_2", 0)),
            float(h.get("target_pct_3", 0)),
            float(h.get("fixed_pct", 0)),
            str(h.get("coingecko_id", "")),
            str(h.get("split_adjusted_through", "")),
        ])
    for _attempt in range(3):
        try:
            holdings_sheet = sh.worksheet("holdings")
            holdings_sheet.clear()
            time.sleep(0.5)
            holdings_sheet.update(rows)
            break
        except Exception as e:
            if "429" in str(e) and _attempt < 2:
                time.sleep(2 ** _attempt)
            else:
                break  # silently continue

    # Save trades
    trades = data.get("trades", [])
    trade_headers = ["id", "date", "ticker", "action", "qty",
                     "price_usd", "total_usd", "fees_usd",
                     "notes", "emotion", "strategy", "realized_pnl", "funding"]
    trade_rows = [trade_headers]
    for t in trades:
        trade_rows.append([
            str(t.get("id", "")),
            str(t.get("date", "")),
            str(t.get("ticker", "")),
            str(t.get("action", "")),
            float(t.get("qty", 0)),
            float(t.get("price_usd", 0)),
            float(t.get("total_usd", 0)),
            float(t.get("fees_usd", 0)),
            str(t.get("notes", "")),
            str(t.get("emotion", "")),
            str(t.get("strategy", "")),
            str(t.get("realized_pnl", "")) if t.get("realized_pnl") is not None else "",
            str(t.get("funding", "") or "cash"),
        ])
    for _attempt in range(3):
        try:
            trades_sheet = sh.worksheet("trades")
            trades_sheet.clear()
            time.sleep(0.5)
            trades_sheet.update(trade_rows)
            break
        except Exception as e:
            if "429" in str(e) and _attempt < 2:
                time.sleep(2 ** _attempt)
            else:
                break  # silently continue

    # Save meta
    for _attempt in range(3):
        try:
            meta_sheet = sh.worksheet("meta")
            meta_sheet.clear()
            meta_sheet.update([
                ["usd_cad_rate", "realized_pnl_total"],
                [float(data.get("usd_cad_rate", 1.38)),
                 float(data.get("realized_pnl_total", 0) or 0)],
            ])
            break
        except Exception as e:
            if "429" in str(e) and _attempt < 2:
                time.sleep(2 ** _attempt)
            else:
                break  # silently continue

    # Update session cache immediately so next load doesn't re-read GSheet
    st.session_state["portfolio_cache"] = data
    st.session_state["_gsheet_reload"] = False

# ─── Price fetching ───────────────────────────────────────────────────────────
def _is_yfinance_crumb_error(exc) -> bool:
    """Detect Yahoo's "Invalid Crumb" / 401 Unauthorized auth failure.

    Found live in Streamlit Cloud logs: a wall of repeated identical 401s
    across EVERY ticker in the same cycle — not independent per-ticker
    flakiness. Root cause (confirmed against yfinance's own source):
    yfinance caches its auth crumb/cookie in a process-wide singleton
    (yfinance.data.YfData, built on SingletonMeta). Once that crumb goes
    stale — Yahoo invalidates it, or the very first negotiation after a
    redeploy hits a transient hiccup — EVERY subsequent yfinance call in
    that process fails identically, forever, until the process restarts.
    This is very likely the real explanation behind months of "yfinance
    works, then suddenly every ticker fails at once for the rest of the
    session" reports throughout this app's history."""
    msg = str(exc).lower()
    return "crumb" in msg or "unauthorized" in msg or "401" in msg


def _reset_yfinance_auth():
    """Clear yfinance's cached crumb/cookie so the NEXT call renegotiates
    fresh instead of repeating the same stale 401 for the rest of this
    process's life (see _is_yfinance_crumb_error). Best-effort — yfinance
    doesn't publish this as a supported API, so if a future yfinance
    version renames/removes these internals, this just becomes a no-op
    rather than breaking anything."""
    try:
        import yfinance.data as _yfdata
        _inst = _yfdata.YfData()
        if _inst._crumb is not None:  # only log when there was actually something to clear
            print("[yfinance] Detected Invalid Crumb / 401 — resetting cached auth crumb/cookie")
        _inst._crumb = None
        _inst._cookie = None
    except Exception:
        pass


def _ensure_yfinance_crumb_sane():
    """Proactive companion to _reset_yfinance_auth — call once at the top
    of a fetch cycle, before looping over tickers.

    Confirmed directly against yfinance's source (YfData._get_crumb_basic):
    when Yahoo 429s the crumb-issuing endpoint, yfinance sets
    self._crumb = <the error response body> BEFORE raising — so the
    singleton is left holding literal text like "Too Many Requests" (or an
    HTML error page), not None. Every later call's cheap-reuse check is
    only `if self._crumb is not None`, so that poisoned text gets reused
    as a real crumb on every subsequent request for the rest of the
    process's life, guaranteeing "Invalid Crumb" 401s from then on — this
    is what the reactive per-exception reset was cleaning up AFTER the
    fact, one failed ticker at a time. Checking for these known-bad
    shapes up front means a cycle that starts after the rate-limit window
    has passed can get a clean crumb on ticker #1 instead of #2 or #3."""
    def _looks_poisoned(c):
        return c is not None and (not isinstance(c, str) or "Too Many Requests" in c
                                   or "<html>" in c.lower() or len(c) > 100)

    try:
        import yfinance.data as _yfdata
        _inst = _yfdata.YfData()
        if _looks_poisoned(_inst._crumb):
            print(f"[yfinance] Cached crumb looks poisoned ({_inst._crumb[:80]!r}...) — clearing before this fetch cycle")
            _inst._crumb = None
            _inst._cookie = None

        # Active warm-up, not just passive poison-checking: on a FRESH
        # process (right after any redeploy, or after Streamlit Community
        # Cloud puts an idle app to sleep and a visit wakes it back up —
        # same cold-start situation either way) _crumb starts as None, so
        # the check above never even fires; the very first negotiation
        # still has to happen somewhere, and if THAT specific attempt hits
        # Yahoo's rate limit, every ticker in this first cycle falls
        # through to the Finnhub fallback with no retry.
        #
        # Deliberately a SHORT, few-seconds budget, not a long one — tried
        # widening this to 6 tries/~17.5s on the theory that a cold
        # container's first network calls might just be slow, but live
        # Streamlit Cloud logs showed the real failure mode is a SUSTAINED
        # Yahoo rate-limit/block lasting HOURS (same "Crumb fetch
        # rate-limited (HTTP 429)" + "Invalid Crumb" 401s recurring across
        # three separate redeploys over 2.5+ hours) — a known, broader
        # pattern of Yahoo clamping down on cloud/datacenter IP ranges
        # shared by many unrelated apps, not something specific to this
        # app's request pattern. A few extra seconds of retry here cannot
        # out-wait an hours-long block; it only adds pointless latency to
        # every cold start for zero benefit in that case. Kept short so a
        # GENUINELY brief, seconds-long blip still gets a couple of
        # chances, without taxing every cold start on the (more common,
        # per the logs) sustained-block days where retrying longer
        # wouldn't have helped anyway.
        if _inst._crumb is None:
            for _attempt in range(3):
                try:
                    _inst._get_cookie_and_crumb()
                except Exception:
                    pass
                if _inst._crumb is not None and not _looks_poisoned(_inst._crumb):
                    break
                if _looks_poisoned(_inst._crumb):
                    _inst._crumb = None
                    _inst._cookie = None
                time.sleep(1.5)
    except Exception:
        pass


@st.cache_data(ttl=86400)  # splits are rare, announced in advance — once a
# day is plenty and keeps this from hammering yfinance on every rerun/60s
# auto-refresh.
def fetch_recent_splits(tickers: tuple) -> dict:
    """{ticker: [(date_str, ratio), ...]} — every stock-split event
    yfinance has on record for each stock/ETF ticker. `ratio` follows
    yfinance's own convention: new_qty = old_qty * ratio (e.g. 2.0 for a
    2-for-1 forward split, 0.333333 for a 1-for-3 reverse split). Crypto
    tickers don't have this concept (not queried — callers should only
    pass stock/etf tickers). Used both to retroactively restate a BUY
    trade's price/qty for the Trade Journal's P&L display (comparing a
    pre-split price against today's post-split price otherwise produces
    wildly wrong numbers — confirmed live: ETHA's 1-for-3 reverse split on
    2026-10-06 made a 9/24 buy at $20.25 show as "+176% P&L" against
    today's ~$56 instead of its real ~-8%) and to auto-adjust a holding's
    stored qty/acb_usd going forward (see apply_stock_splits())."""
    result = {}
    for ticker in tickers:
        try:
            s = yf.Ticker(ticker).splits
            if s is not None and not s.empty:
                result[ticker] = [
                    (d.strftime("%Y-%m-%d"), float(r)) for d, r in s.items()
                ]
        except Exception:
            pass
    return result


def apply_stock_splits(portfolio: dict) -> tuple[dict, list[str]]:
    """Detect and auto-adjust stock/ETF holdings for any split that
    happened SINCE this feature started tracking that ticker. Returns
    (portfolio, messages) — messages is non-empty only when something was
    actually adjusted, which signals the caller to persist + notify.

    Deliberately does NOT retroactively replay a ticker's full split
    history the first time it sees that holding: this app had a real
    incident where a holding's qty/acb_usd got corrupted (unrelated to
    splits) and had to be fixed by hand using numbers from the user's
    broker. Blindly reconciling against yfinance's full split history on
    first run can't tell "this value is wrong and needs the split
    applied" apart from "this value is already correct because a user
    just fixed it by hand" — replaying a split against already-correct
    data would silently corrupt it again, the opposite of the point.
    So the first time a holding is seen, its current qty/acb_usd is
    trusted as-is and a `split_adjusted_through` baseline (today) is
    recorded; only splits announced AFTER that baseline get auto-applied
    on later runs, which is safe since nothing could have already been
    manually fixed for a split that hadn't happened yet."""
    holdings = portfolio.get("holdings", [])
    stock_etf_tickers = tuple(sorted({
        h["ticker"].upper() for h in holdings if h.get("type") in ("stock", "etf")
    }))
    if not stock_etf_tickers:
        return portfolio, []

    all_splits = fetch_recent_splits(stock_etf_tickers)
    today = datetime.now().strftime("%Y-%m-%d")
    messages = []

    for h in holdings:
        if h.get("type") not in ("stock", "etf"):
            continue
        ticker = h["ticker"].upper()

        baseline = h.get("split_adjusted_through")
        if not baseline:
            # First time tracking this holding under this feature — trust
            # its current qty/acb_usd as-is and start watching from today.
            h["split_adjusted_through"] = today
            continue

        splits = all_splits.get(ticker)
        if not splits:
            continue
        pending = sorted(
            [(d, r) for d, r in splits if d > baseline and r and r > 0],
            key=lambda x: x[0],
        )
        if not pending:
            continue

        for split_date, ratio in pending:
            old_qty, old_acb = h["qty"], h["acb_usd"]
            h["qty"] = old_qty * ratio
            h["acb_usd"] = old_acb / ratio
            # Restate historical trade records logged before this split
            # too, so the Trade Journal's stored qty/price stay in today's
            # share-count terms (its P&L display already corrects for an
            # unadjusted record live — see _trade_pnl in main() — but the
            # stored record itself should match going forward).
            for t in portfolio.get("trades", []):
                if t.get("ticker", "").upper() == ticker and t.get("date", "") < split_date:
                    t["qty"] = t.get("qty", 0) * ratio
                    if t.get("price_usd"):
                        t["price_usd"] = t["price_usd"] / ratio
            kind = "split" if ratio >= 1 else "reverse split"
            messages.append(
                f"📐 {ticker}: detected a {kind} on {split_date} (ratio {ratio:.4f}) — "
                f"auto-adjusted qty {old_qty:.4f} → {h['qty']:.4f} and avg price "
                f"${old_acb:.4f} → ${h['acb_usd']:.4f}."
            )
        h["split_adjusted_through"] = pending[-1][0]

    return portfolio, messages


@st.cache_data(ttl=300)
def fetch_prices(tickers: tuple) -> dict:
    """Fetch stock/ETF prices via yfinance (one-by-one), crypto via CoinGecko."""
    _ensure_yfinance_crumb_sane()
    prices = {}

    # --- Stocks & ETFs via yfinance (one by one to avoid batch parse failures) ---
    stock_tickers = [t for t in tickers if t not in COINGECKO_MAP and t != "CASH"]
    for ticker in stock_tickers:
        fetched = False
        # Primary: yf.download — more reliable on Cloud
        try:
            raw = yf.download(
                ticker, period="5d", interval="1d",
                progress=False, auto_adjust=True
            )
            if not raw.empty:
                close_series = raw["Close"]
                if hasattr(close_series, "squeeze"):
                    close_series = close_series.squeeze()
                last_price = float(close_series.dropna().iloc[-1])
                if last_price > 0:
                    prices[ticker] = last_price
                    fetched = True
        except Exception as e:
            if _is_yfinance_crumb_error(e):
                _reset_yfinance_auth()
        # Fallback: fast_info
        if not fetched:
            try:
                fi = yf.Ticker(ticker).fast_info
                last_price = float(fi.last_price or 0)
                if last_price > 0:
                    prices[ticker] = last_price
            except Exception as e:
                if _is_yfinance_crumb_error(e):
                    _reset_yfinance_auth()

    # --- Crypto via CoinGecko (primary) with rate limit handling ---
    cg_ids = {k: v for k, v in COINGECKO_MAP.items() if k in tickers}
    if cg_ids:
        ids_str = ",".join(cg_ids.values())
        url = (f"https://api.coingecko.com/api/v3/simple/price"
               f"?ids={ids_str}&vs_currencies=usd")
        for _attempt in range(5):
            try:
                resp = requests.get(
                    url, timeout=20,
                    headers=COINGECKO_HEADERS,
                )
                if resp.status_code == 429:
                    time.sleep(3 ** _attempt)   # 3, 9, 27, 81s
                    continue
                if resp.status_code != 200:
                    time.sleep(2)
                    continue
                data = resp.json()
                for ticker, cg_id in cg_ids.items():
                    if cg_id in data and "usd" in data[cg_id]:
                        prices[ticker] = float(data[cg_id]["usd"])
                if any(t in prices for t in cg_ids):
                    break   # got at least some prices
            except Exception:
                time.sleep(2)
                continue

        # Individual fallback for any still missing
        missing = [t for t in cg_ids if t not in prices]
        for ticker in missing:
            cg_id = cg_ids[ticker]
            for _attempt in range(3):
                try:
                    resp = requests.get(
                        f"https://api.coingecko.com/api/v3/simple/price"
                        f"?ids={cg_id}&vs_currencies=usd",
                        timeout=10,
                        headers=COINGECKO_HEADERS,
                    )
                    if resp.status_code == 429:
                        time.sleep(3 ** _attempt)
                        continue
                    if resp.status_code == 200:
                        data = resp.json()
                        if cg_id in data:
                            prices[ticker] = float(data[cg_id]["usd"])
                    break
                except Exception:
                    time.sleep(1)
                    continue
            time.sleep(0.5)  # small delay between individual calls

    # --- USD/CAD rate ---
    try:
        prices["USDCAD"] = float(yf.Ticker("CAD=X").fast_info.last_price)
    except Exception:
        prices["USDCAD"] = 1.38

    return prices

# ─── 7-day P&L ───────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def fetch_prices_7d(holdings_tuple) -> dict:
    """Fetch price from ~7 trading days ago. yfinance for stocks/ETFs, CoinGecko for crypto."""
    YF_MAP = {
        "IBIT": "IBIT", "ETHA": "ETHA", "GLD": "GLD",
        "MSFT": "MSFT", "NVDA": "NVDA",
    }
    # Crypto tickers individually cross-checked live against CoinGecko and
    # confirmed their "-USD" yfinance ticker is the SAME coin (not a symbol
    # collision) — safe to keep on the fast/reliable yfinance path instead
    # of spending CoinGecko's tighter free-tier rate limit on every one of
    # them. Any crypto ticker NOT in this verified whitelist skips yfinance
    # entirely (see below) rather than being assumed safe.
    VERIFIED_CRYPTO_YF = {
        "SOL": "SOL-USD", "LINK": "LINK-USD", "ENA": "ENA-USD",
        "WLD": "WLD-USD", "ONDO": "ONDO-USD", "ROSE": "ROSE-USD",
    }
    prices_7d = {}

    for ticker, htype in holdings_tuple:
        if htype == "cash":
            continue

        # An UNVERIFIED crypto ticker goes straight to CoinGecko — never
        # yfinance. Verified live that yfinance can return NON-EMPTY, WRONG
        # data for a crypto ticker it doesn't actually carry instead of
        # cleanly failing: bare "SUI" silently resolves to an unrelated
        # ~$112 stock (real SUI ~$1.26), and even the "-USD" suffixed
        # "JUP-USD" resolves to a ~$0.0004 unrelated asset (real JUP ~$0.37)
        # — a "try yfinance, fall back to CoinGecko on failure" pattern
        # can't catch a WRONG success, so an unverified ticker can't use it.
        if htype == "crypto" and ticker not in VERIFIED_CRYPTO_YF:
            cg_id = COINGECKO_MAP.get(ticker)
            if cg_id:
                for _attempt in range(3):
                    try:
                        resp = requests.get(
                            f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                            f"?vs_currency=usd&days=10&interval=daily",
                            timeout=10,
                            headers=COINGECKO_HEADERS,
                        )
                        if resp.status_code == 429:
                            time.sleep(2 ** _attempt)
                            continue
                        chart = resp.json()
                        prices_list = chart.get("prices", [])
                        if len(prices_list) >= 8:
                            prices_7d[ticker] = float(prices_list[-8][1])
                        elif len(prices_list) >= 2:
                            prices_7d[ticker] = float(prices_list[0][1])
                        break
                    except Exception:
                        time.sleep(1)
                        continue
            continue

        # Stocks/ETFs, plus verified-safe crypto — all safe on yfinance
        yf_ticker = VERIFIED_CRYPTO_YF.get(ticker) or YF_MAP.get(ticker, ticker)

        for _attempt in range(2):
            try:
                data = yf.download(
                    yf_ticker, period="14d", interval="1d",
                    progress=False, auto_adjust=True
                )
                if data.empty:
                    time.sleep(0.5)
                    continue
                close = data["Close"].squeeze().dropna()
                if len(close) < 2:
                    continue
                target_idx = max(0, len(close) - 8)
                prices_7d[ticker] = float(close.iloc[target_idx])
                break
            except Exception:
                time.sleep(0.5)
                continue

        # Fallback: CoinGecko if even a verified-good yfinance ticker
        # somehow came back empty this cycle (e.g. transient Yahoo outage)
        if ticker not in prices_7d and htype == "crypto":
            cg_id = COINGECKO_MAP.get(ticker)
            if cg_id:
                for _attempt in range(3):
                    try:
                        resp = requests.get(
                            f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                            f"?vs_currency=usd&days=10&interval=daily",
                            timeout=10,
                            headers=COINGECKO_HEADERS,
                        )
                        if resp.status_code == 429:
                            time.sleep(2 ** _attempt)
                            continue
                        chart = resp.json()
                        prices_list = chart.get("prices", [])
                        if len(prices_list) >= 8:
                            prices_7d[ticker] = float(prices_list[-8][1])
                        elif len(prices_list) >= 2:
                            prices_7d[ticker] = float(prices_list[0][1])
                        break
                    except Exception:
                        time.sleep(1)
                        continue

    return prices_7d


@st.cache_data(ttl=300)
def fetch_prices_1d(holdings_tuple) -> dict:
    """Fetch yesterday's closing price for each non-cash holding."""
    TICKER_MAP = {
        "IBIT":  "IBIT",
        "ETHA":  "ETHA",
        "GLD":   "GLD",
        "MSFT":  "MSFT",
        "NVDA":  "NVDA",
    }
    # Crypto tickers individually cross-checked live against CoinGecko and
    # confirmed their "-USD" yfinance ticker is the SAME coin (not a symbol
    # collision) — safe to keep on the fast/reliable yfinance path instead
    # of spending CoinGecko's tighter free-tier rate limit on every one of
    # them. Any crypto ticker NOT in this verified whitelist skips yfinance
    # entirely (see below) rather than being assumed safe.
    VERIFIED_CRYPTO_YF = {
        "SOL": "SOL-USD", "LINK": "LINK-USD", "ENA": "ENA-USD",
        "WLD": "WLD-USD", "ONDO": "ONDO-USD", "ROSE": "ROSE-USD",
    }
    prices_1d = {}
    for ticker, htype in holdings_tuple:
        if htype == "cash":
            continue

        # An UNVERIFIED crypto ticker goes straight to CoinGecko — never
        # yfinance. Verified live that yfinance can return NON-EMPTY, WRONG
        # data for a crypto ticker it doesn't actually carry instead of
        # cleanly failing: bare "SUI" silently resolves to an unrelated
        # ~$112 stock (real SUI ~$1.26), and even the "-USD" suffixed
        # "JUP-USD" resolves to a ~$0.0004 unrelated asset (real JUP ~$0.37)
        # — a "try yfinance, fall back to CoinGecko on failure" pattern
        # can't catch a WRONG success, so an unverified ticker can't use it.
        if htype == "crypto" and ticker not in VERIFIED_CRYPTO_YF:
            cg_id = COINGECKO_MAP.get(ticker)
            if cg_id:
                for _attempt in range(3):
                    try:
                        resp = requests.get(
                            f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                            f"?vs_currency=usd&days=5&interval=daily",
                            timeout=10,
                            headers=COINGECKO_HEADERS,
                        )
                        if resp.status_code == 429:
                            time.sleep(2 ** _attempt)
                            continue
                        chart = resp.json()
                        prices_list = chart.get("prices", [])
                        if len(prices_list) >= 2:
                            prices_1d[ticker] = float(prices_list[-2][1])
                        break
                    except Exception:
                        time.sleep(1)
                        continue
            continue

        # Stocks/ETFs, plus verified-safe crypto — all safe on yfinance
        yf_ticker = VERIFIED_CRYPTO_YF.get(ticker) or TICKER_MAP.get(ticker, ticker)
        for _attempt in range(3):
            try:
                data = yf.download(
                    yf_ticker, period="5d", interval="1d",
                    progress=False, auto_adjust=True
                )
                if data.empty:
                    time.sleep(0.5)
                    continue
                close = data["Close"].squeeze().dropna()
                if len(close) < 2:
                    continue
                prices_1d[ticker] = float(close.iloc[-2])
                break
            except Exception:
                time.sleep(0.5)
                continue

        # Fallback: CoinGecko if even a verified-good yfinance ticker
        # somehow came back empty this cycle (e.g. transient Yahoo outage) —
        # same reasoning as fetch_prices_7d's equivalent fallback (found via
        # a real ticker, PENGU, with no Yahoo listing at all).
        if ticker not in prices_1d and htype == "crypto":
            cg_id = COINGECKO_MAP.get(ticker)
            if cg_id:
                for _attempt in range(3):
                    try:
                        resp = requests.get(
                            f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                            f"?vs_currency=usd&days=5&interval=daily",
                            timeout=10,
                            headers=COINGECKO_HEADERS,
                        )
                        if resp.status_code == 429:
                            time.sleep(2 ** _attempt)
                            continue
                        chart = resp.json()
                        prices_list = chart.get("prices", [])
                        if len(prices_list) >= 2:
                            prices_1d[ticker] = float(prices_list[-2][1])
                        break
                    except Exception:
                        time.sleep(1)
                        continue
    return prices_1d


def calc_7d_pnl(df, prices_7d) -> tuple[float, float, str]:
    total_now = 0.0
    total_7d  = 0.0
    covered   = 0
    total_non_cash = 0

    for _, row in df.iterrows():
        if row["type"] == "cash":
            continue
        total_non_cash += 1
        p7 = prices_7d.get(row["ticker"])
        if p7 is None:
            continue
        qty = row["qty"]
        total_now += qty * row["price_usd"]
        total_7d  += qty * p7
        covered   += 1

    pnl_usd  = total_now - total_7d
    pnl_pct  = (pnl_usd / total_7d * 100) if total_7d > 0 else 0.0
    if covered == total_non_cash:
        coverage = f"All {covered} assets"
    else:
        coverage = f"{covered}/{total_non_cash} assets tracked"
    return pnl_usd, pnl_pct, coverage


# ─── Build holdings dataframe ────────────────────────────────────────────────
def build_holdings_df(holdings, prices, usdcad):
    rows = []
    for h in holdings:
        ticker   = h["ticker"]
        qty      = h["qty"]
        acb_usd  = h["acb_usd"]
        target   = h["target_pct"]
        htype    = h["type"]
        if qty == 0 and htype != "cash":
            continue

        if htype == "cash":
            # Cash stored in USD equivalent
            price_usd = 1.0
        else:
            price_usd = prices.get(ticker)
            if price_usd is None or price_usd <= 0:
                price_usd = acb_usd  # fallback only if truly missing
            price_usd = float(price_usd)

        value_usd  = qty * price_usd
        value_cad  = value_usd * usdcad
        cost_usd   = qty * acb_usd
        gain_usd   = value_usd - cost_usd
        gain_pct   = (gain_usd / cost_usd * 100) if cost_usd > 0 else 0.0

        rows.append({
            "name":       h["name"],
            "ticker":     ticker,
            "type":       htype,
            "qty":        qty,
            "acb_usd":    acb_usd,
            "price_usd":  price_usd,
            "value_usd":  value_usd,
            "value_cad":  value_cad,
            "cost_usd":   cost_usd,
            "gain_usd":   gain_usd,
            "gain_pct":   gain_pct,
            "target_pct": target,
            "target_pct_2": h.get("target_pct_2", 0),
            "target_pct_3": h.get("target_pct_3", 0),
            "fixed_pct": h.get("fixed_pct", 0),
        })

    df = pd.DataFrame(rows)
    total_usd = df["value_usd"].sum()
    total_cost_usd = df["cost_usd"].sum()
    df["alloc_pct"] = (df["value_usd"] / total_usd * 100).round(2) if total_usd > 0 else 0
    # Cost-basis weight: what share of the money actually PUT IN went to
    # this asset, vs. alloc_pct which is share of what it's worth NOW.
    # The gap between the two is how much a position's relative weight has
    # drifted purely from price performance rather than new buys/sells.
    df["cost_alloc_pct"] = (df["cost_usd"] / total_cost_usd * 100).round(2) if total_cost_usd > 0 else 0
    df["drift_pct"] = (df["alloc_pct"] - df["fixed_pct"]).round(2)

    # Alert threshold: ±10pp for stocks, ±50pp for crypto
    def alert(row):
        if row["type"] in ("crypto", "etf"):
            return abs(row["drift_pct"]) >= 50
        elif row["type"] == "stock":
            return abs(row["drift_pct"]) >= 10
        return False

    df["alert"] = df.apply(alert, axis=1)
    df["total_usd"] = total_usd

    return df, total_usd

# ─── Charts ───────────────────────────────────────────────────────────────────
def waterfall_pnl_chart(df):
    """Horizontal P&L bars, sorted high to low (most profitable at top) —
    same style as Recovery Road/Current Return: ticker names read normally
    instead of needing a rotated x-axis, easier to scan top to bottom."""
    _priv = is_privacy_on()
    # Ascending so the largest P&L ends up at the TOP — Plotly draws the
    # first y-category at the bottom of a category axis.
    df_plot = (df[df["type"] != "cash"]
               .copy()
               .sort_values("gain_usd", ascending=True)
               .reset_index(drop=True))

    bar_colors = [mask_color("#00d4aa" if v >= 0 else "#ff6b35") for v in df_plot["gain_usd"]]
    labels = ([""] * len(df_plot) if _priv else [
        f"{'+' if v >= 0 else ''}${v:,.0f} ({'+' if p >= 0 else ''}{p:.1f}%)"
        for v, p in zip(df_plot["gain_usd"], df_plot["gain_pct"])
    ])

    # Per-bar text position: forcing "inside" for every bar fixed the
    # mobile overlap (a long negative bar's "outside" label used to get
    # pushed past its tip, into the y-axis ticker names) — but a genuinely
    # SHORT bar (e.g. GOOGL's +$37) is too narrow to fit text inside it, so
    # Plotly's forced "inside" was hiding it outright ("mất số liệu"). A
    # short bar sits close to $0, far from the axis edge either way, so
    # "outside" is safe there — only LONG bars (whose tip approaches the
    # axis edge) need to stay "inside". Threshold: 12% of the largest |P&L|.
    _max_abs = max((abs(v) for v in df_plot["gain_usd"]), default=1) or 1
    text_positions, text_colors = [], []
    for v in df_plot["gain_usd"]:
        if abs(v) >= _max_abs * 0.12:
            text_positions.append("inside")
            text_colors.append("#ffffff")
        else:
            text_positions.append("outside")
            text_colors.append(mask_color("#00a37a" if v >= 0 else "#c2410c"))

    fig = go.Figure()

    _bar_hover = {"hoverinfo": "skip"} if _priv else {"hovertemplate": "<b>%{y}</b><br>P&L: %{text}<extra></extra>"}

    fig.add_trace(go.Bar(
        y=df_plot["name"],
        x=df_plot["gain_usd"],
        orientation="h",
        name="P&L (USD)",
        marker=dict(color=bar_colors, opacity=0.9, line=dict(width=0)),
        text=labels,
        textposition=text_positions,
        insidetextanchor="end",
        textfont=dict(size=9, family="IBM Plex Mono", color=text_colors),
        cliponaxis=False,
        **_bar_hover,
    ))

    _zero_line_kwargs = {} if _priv else dict(
        annotation_text="$0", annotation_position="top",
        annotation_font=dict(size=9, color="#666666", family="IBM Plex Mono"),
    )
    fig.add_vline(x=0, line_color="#999999", line_width=1.5, **_zero_line_kwargs)

    # Extra x-range padding on both ends so the outside labels — which can
    # be fairly wide ("$-58,230 (-72.5%)") — have room to render instead of
    # getting cropped at the plot edge (NVDA's small bar near $0 was
    # clipping on the right, ENA's long bar was clipping on the left).
    min_pnl = df_plot["gain_usd"].min()
    max_pnl = df_plot["gain_usd"].max()
    _pnl_span = max(max_pnl - min_pnl, 1)
    _pnl_pad = _pnl_span * 0.22
    x_range = [min_pnl - _pnl_pad, max_pnl + _pnl_pad]

    total_pnl  = df_plot["gain_usd"].sum()
    sign       = "+" if total_pnl >= 0 else ""
    pnl_color  = "#00d4aa" if total_pnl >= 0 else "#ff6b35"
    _total_text = "••••" if _priv else f"{sign}${total_pnl:,.0f}"

    _title_text = (
        f"P&L by Asset  "
        f"<span style='font-size:12px;color:{'#888' if _priv else pnl_color};'>"
        f"Total P&L: {_total_text}</span>"
    )

    fig.update_layout(
        title=dict(
            text=_title_text,
            font=dict(color="#f7931a", size=14, family="IBM Plex Mono"),
            x=0,
            xanchor="left",
            pad=dict(l=8),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="IBM Plex Mono", color="#555555", size=11),
        margin=dict(t=60, b=40, l=80, r=40),
        height=max(380, len(df_plot) * 38 + 80),
        bargap=0.3,
        xaxis=dict(
            title="P&L (USD)",
            gridcolor="#eeeeee",
            color="#888888",
            tickprefix="$",
            tickformat=",.0f",
            zeroline=False,
            range=x_range,
            showticklabels=not _priv,
        ),
        yaxis=dict(
            gridcolor="#eeeeee",
            color="#888888",
            showticklabels=not _priv,
        ),
        showlegend=False,
    )
    return fig


def risk_position_sizing_chart(df):
    """
    Risk-Adjusted Position Sizing chart.
    X = P&L USD, signed (loss left, profit right — matches bubble color)
    Y = Actual% / Target3% ratio (allocation vs conviction)
    Bubble size = Value USD
    Color = gain_pct (red = loss, green = profit)
    """
    _priv = is_privacy_on()
    df_plot = df[(df["type"] != "cash") & (df["qty"] > 0)].copy()
    if df_plot.empty:
        return None

    df_has_target = df_plot[df_plot["target_pct_3"] > 0].copy()
    df_no_target  = df_plot[df_plot["target_pct_3"] <= 0].copy()

    if df_has_target.empty:
        return None

    df_has_target["ratio"] = (df_has_target["alloc_pct"] / df_has_target["target_pct_3"]).round(3)

    max_val = df_has_target["value_usd"].max()
    bubble_sizes = (df_has_target["value_usd"] / max_val * 55 + 12).tolist()

    colors = ["#00d4aa" if g >= 0 else "#ff6b35" for g in df_has_target["gain_pct"]]

    fig = go.Figure()

    # X uses SIGNED gain_usd (was |gain_usd|) so loss sits left / profit
    # sits right, matching bubble color — the old unsigned version put big
    # winners and big losers on the same (right) side, so a quadrant label
    # that assumed "right = loss" could misfire on a large winner.
    _has_target_hover = (
        {"hoverinfo": "skip"} if _priv else {"hovertemplate": (
            "<b>%{text}</b><br>"
            "P&L: $%{customdata[0]:+,.0f} (%{customdata[1]:+.1f}%)<br>"
            "Actual: %{customdata[2]:.1f}% vs Target3: %{customdata[3]:.1f}%<br>"
            "Allocation ratio: %{customdata[4]:.2f}x<br>"
            "Value: $%{customdata[5]:,.0f}"
            "<extra></extra>"
        )}
    )

    fig.add_trace(go.Scatter(
        x=df_has_target["gain_usd"],
        y=df_has_target["ratio"],
        mode="markers+text",
        name="Holdings",
        text=["" for _ in range(len(df_has_target))] if _priv else df_has_target["name"],
        textposition="top center",
        textfont=dict(size=11, family="IBM Plex Mono", color="#333333"),
        marker=dict(
            size=bubble_sizes,
            color=colors,
            opacity=0.85,
            line=dict(width=2, color="#ffffff"),
        ),
        customdata=list(zip(
            df_has_target["gain_usd"],
            df_has_target["gain_pct"],
            df_has_target["alloc_pct"],
            df_has_target["target_pct_3"],
            df_has_target["ratio"],
            df_has_target["value_usd"],
        )),
        **_has_target_hover,
    ))

    if not df_no_target.empty:
        _no_target_hover = (
            {"hoverinfo": "skip"} if _priv
            else {"hovertemplate": "<b>%{text}</b><br>No Target 3 set<extra></extra>"}
        )
        fig.add_trace(go.Scatter(
            x=df_no_target["gain_usd"],
            y=[1.0] * len(df_no_target),
            mode="markers+text",
            name="No target set",
            text=["" for _ in range(len(df_no_target))] if _priv else df_no_target["name"],
            textposition="top center",
            textfont=dict(size=10, family="IBM Plex Mono", color="#aaaaaa"),
            marker=dict(size=12, color="#dddddd", opacity=0.5,
                        line=dict(width=1, color="#bbbbbb")),
            **_no_target_hover,
        ))

    # Real thresholds, not paper corners: y=1.0 is an absolute, meaningful
    # line ("actual allocation matches target") — keep it fixed. x=0 is the
    # equally absolute loss/profit divider, now that X carries a sign.
    fig.add_hline(
        y=1.0,
        line_color="#888888", line_width=1.5, line_dash="dash",
        annotation_text="Perfect allocation",
        annotation_position="right",
        annotation_font=dict(size=9, color="#888888", family="IBM Plex Mono"),
    )
    fig.add_vline(
        x=0,
        line_color="#999999", line_width=1.5, line_dash="dot",
    )

    # Quadrant labels anchored to real data coordinates around (0, 1.0) —
    # not the chart's paper-space corners — so a label only sits near a
    # bubble when that bubble genuinely qualifies for it. The axis range is
    # set explicitly (Plotly doesn't auto-pad for annotations), with a wide
    # buffer beyond the actual data so a label always lands in genuinely
    # empty margin space, never on top of the bubble/text cluster that
    # happens to sit at the data's own min/max (e.g. several small,
    # near-breakeven holdings can all cluster right at the extreme corner).
    x_min, x_max = df_has_target["gain_usd"].min(), df_has_target["gain_usd"].max()
    y_min, y_max = df_has_target["ratio"].min(), df_has_target["ratio"].max()
    x_span = max(x_max - x_min, 1000)
    y_span = max(y_max - y_min, 0.1)
    x_buf = max(x_span * 0.35, 6000)
    y_buf = max(y_span * 0.35, 0.08)

    x_axis_min = min(x_min - x_buf, -x_buf)
    x_axis_max = max(x_max + x_buf, x_buf)
    y_axis_min = min(y_min - y_buf, 1.0 - y_buf - 0.1)
    y_axis_max = max(y_max + y_buf, 1.0 + y_buf)

    # Labels sit inside that buffer zone, close to the outer edge — i.e.
    # strictly beyond where any real bubble can be (bubbles only ever fall
    # within [x_min, x_max] / [y_min, y_max]).
    left_x   = x_axis_min + x_buf * 0.05
    right_x  = x_axis_max - x_buf * 0.05
    top_y    = y_axis_max - y_buf * 0.1
    bottom_y = y_axis_min + y_buf * 0.1

    fig.add_annotation(
        x=left_x, y=top_y, xref="x", yref="y",
        text="🔥 Overweight · big loss",
        showarrow=False,
        font=dict(size=9, color="#cc3300", family="IBM Plex Mono"),
        xanchor="left", yanchor="top",
        bgcolor="rgba(255,224,212,0.7)", borderpad=3,
    )
    fig.add_annotation(
        x=right_x, y=top_y, xref="x", yref="y",
        text="🚀 Overweight · big win",
        showarrow=False,
        font=dict(size=9, color="#007a5e", family="IBM Plex Mono"),
        xanchor="right", yanchor="top",
        bgcolor="rgba(212,245,238,0.7)", borderpad=3,
    )
    fig.add_annotation(
        x=left_x, y=bottom_y, xref="x", yref="y",
        text="⚠️ Underweight · big loss",
        showarrow=False,
        font=dict(size=9, color="#8a6d00", family="IBM Plex Mono"),
        xanchor="left", yanchor="bottom",
        bgcolor="rgba(255,248,204,0.7)", borderpad=3,
    )
    fig.add_annotation(
        x=right_x, y=bottom_y, xref="x", yref="y",
        text="💧 Underweight · DCA candidate",
        showarrow=False,
        font=dict(size=9, color="#007a5e", family="IBM Plex Mono"),
        xanchor="right", yanchor="bottom",
        bgcolor="rgba(212,245,238,0.7)", borderpad=3,
    )

    fig.update_layout(
        title=dict(
            text="Risk-Adjusted Position Sizing  "
                 "<span style='font-size:11px;color:#888;'>"
                 "X = P&L USD (loss ← 0 → profit) · Y = Actual/Target3 ratio · bubble = value</span>",
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="IBM Plex Mono", color="#555555", size=11),
        margin=dict(t=60, b=70, l=70, r=110),
        height=440,
        xaxis=dict(
            title="P&L (USD)",
            gridcolor="#eeeeee", color="#888888",
            tickprefix="$", tickformat=",.0f",
            zeroline=False,
            range=[x_axis_min, x_axis_max],
            showticklabels=not _priv,
        ),
        yaxis=dict(
            title="Actual % / Target % 3 (ratio)",
            gridcolor="#eeeeee", color="#888888",
            tickformat=".1f",
            ticksuffix="x",
            zeroline=False,
            range=[y_axis_min, y_axis_max],
            showticklabels=not _priv,
        ),
        legend=dict(
            font=dict(size=11, color="#555555"),
            bgcolor="rgba(0,0,0,0)",
            orientation="h", y=-0.15, x=0,
        ),
    )
    return fig


def cost_vs_value_chart(df):
    """Grouped bar chart: for each holding, a Cost bar (grey, neutral) and
    a Value bar (green/orange by gain-or-loss) side by side on the same
    USD axis — Value bar taller than Cost = gain, shorter = loss. Cash
    excluded (its cost always equals its value, nothing to compare)."""
    _priv = is_privacy_on()
    df_plot = df[(df["type"] != "cash") & (df["qty"] > 0)].copy()
    if df_plot.empty:
        return None
    df_plot = df_plot.sort_values("cost_usd", ascending=False).reset_index(drop=True)

    names  = df_plot["name"].tolist()
    costs  = df_plot["cost_usd"].tolist()
    values = df_plot["value_usd"].tolist()
    gains  = df_plot["gain_usd"].tolist()

    value_colors = [mask_color("#00d4aa" if g >= 0 else "#ff6b35") for g in gains]
    _cost_text  = ["" for _ in names] if _priv else [f"${c:,.0f}" for c in costs]
    _value_text = ["" for _ in names] if _priv else [f"${v:,.0f}" for v in values]

    fig = go.Figure()

    _cost_hover = (
        {"hoverinfo": "skip"} if _priv
        else {"hovertemplate": "<b>%{x}</b><br>Cost: $%{y:,.0f}<extra></extra>"}
    )
    fig.add_trace(go.Bar(
        x=names, y=costs,
        name="Cost",
        marker=dict(color="#cccccc"),
        text=_cost_text,
        textposition="outside",
        textfont=dict(size=9, family="IBM Plex Mono", color="#888888"),
        **_cost_hover,
    ))

    _value_hover = (
        {"hoverinfo": "skip"} if _priv
        else {"hovertemplate": "<b>%{x}</b><br>Value: $%{y:,.0f}<extra></extra>"}
    )
    fig.add_trace(go.Bar(
        x=names, y=values,
        name="Value",
        marker=dict(color=value_colors),
        text=_value_text,
        textposition="outside",
        textfont=dict(size=9, family="IBM Plex Mono", color="#555555"),
        **_value_hover,
    ))

    fig.update_layout(
        title=dict(
            text=("Cost vs Value  "
                  "<span style='font-size:11px;color:#888;'>grey = cost, colored = value</span>"),
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="IBM Plex Mono", color="#555555", size=11),
        margin=dict(t=60, b=70, l=70, r=30),
        height=440,
        barmode="group",
        bargap=0.25,
        bargroupgap=0.08,
        xaxis=dict(
            tickangle=-35,
            gridcolor="#eeeeee", color="#888888",
            showticklabels=not _priv,
        ),
        yaxis=dict(
            title="USD",
            tickprefix="$", tickformat=",.0f",
            gridcolor="#eeeeee", color="#888888",
            showticklabels=not _priv,
        ),
        showlegend=True,
        legend=dict(
            font=dict(size=10, color="#555555", family="IBM Plex Mono"),
            orientation="h", y=-0.3, x=0,
        ),
    )
    return fig


def portfolio_heatmap(df):
    """Treemap heatmap: size = value_usd, color = gain_pct."""
    _priv = is_privacy_on()
    df_plot = df[df["type"] != "cash"].copy()
    if df_plot.empty:
        return None

    df_plot["color_val"] = df_plot["gain_pct"].clip(-100, 100)
    # Keep labels real (unique) so treemap boxes stay distinct — only the
    # rendered text/hover is suppressed below when privacy mode is on.
    df_plot["label"] = df_plot.apply(
        lambda r: f"{r['name']}<br>${r['value_usd']:,.0f}<br>{'+' if r['gain_pct']>=0 else ''}{r['gain_pct']:.1f}%",
        axis=1
    )

    _heatmap_hover = (
        {"hoverinfo": "skip"} if _priv else {"hovertemplate": (
            "<b>%{label}</b><br>"
            "Value: $%{customdata[2]:,.0f}<br>"
            "Cost:  $%{customdata[3]:,.0f}<br>"
            "P&L:   $%{customdata[0]:+,.0f} (%{customdata[1]:+.1f}%)"
            "<extra></extra>"
        )}
    )

    fig = go.Figure(go.Treemap(
        labels=df_plot["label"],
        parents=[""] * len(df_plot),
        values=df_plot["value_usd"],
        textinfo="none" if _priv else "label",
        customdata=list(zip(
            df_plot["gain_usd"],
            df_plot["gain_pct"],
            df_plot["value_usd"],
            df_plot["cost_usd"],
        )),
        **_heatmap_hover,
        marker=dict(
            colors=df_plot["color_val"],
            colorscale=[
                [0.0,  "#c0392b"],
                [0.3,  "#e74c3c"],
                [0.45, "#e67e22"],
                [0.5,  "#f39c12"],
                [0.6,  "#27ae60"],
                [1.0,  "#00d4aa"],
            ],
            cmid=0,
            cmin=-100,
            cmax=100,
            showscale=True,
            colorbar=dict(
                title=dict(text="Return %", font=dict(color="#888888", size=10, family="IBM Plex Mono")),
                tickfont=dict(color="#888888", size=10, family="IBM Plex Mono"),
                ticksuffix="%",
                thickness=10,
                len=0.8,
            ),
        ),
        textfont=dict(family="IBM Plex Mono", size=12, color="#ffffff"),
        textposition="middle center",
        tiling=dict(packing="squarify", pad=3),
    ))

    fig.update_layout(
        title=dict(
            text="Portfolio Heatmap  "
                 "<span style='font-size:11px;color:#888;'>size = value · color = P&L %</span>",
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        margin=dict(t=60, b=20, l=10, r=10),
        height=440,
    )
    return fig


def recovery_road_chart(df):
    """Horizontal bar, positioned/sized by the bounded current return %
    (gain_pct) so the chart stays plain and linear — but the LABEL and
    hover on a losing position show the % still needed to recover to
    break-even (the actual "Recovery Road" number, always larger in
    magnitude than the raw loss — e.g. -90% needs +900% to recover),
    since that's the figure this chart exists to answer. Decoupling the
    bar's visual length (bounded, readable) from its printed value
    (unbounded, accurate) avoids the old log-scale axis entirely."""
    _priv = is_privacy_on()
    df_plot = df[
        (df["type"] != "cash") &
        (df["price_usd"] > 0) &
        (df["qty"] > 0) &
        (df["acb_usd"] > 0)
    ].copy()
    if df_plot.empty:
        return None

    # Most profitable at the top: Plotly draws the first y-category at the
    # bottom of a category axis, so ascending order puts the largest last
    # (= at the top).
    df_plot = df_plot.sort_values("gain_pct", ascending=True)

    bar_colors = [mask_color("#00d4aa" if p >= 0 else "#ff6b35") for p in df_plot["gain_pct"]]

    # Same recovery-% formula as the original log-scale version:
    # gain_pct = (price/acb - 1)*100  →  recovery = -gain_pct / (1 + gain_pct/100)
    labels, hover_texts = [], []
    for _, row in df_plot.iterrows():
        g = row["gain_pct"]
        if g >= 0:
            labels.append(f"+{g:.1f}%")
            hover_texts.append(
                f"<b>{row['name']}</b><br>Profit: +{g:.1f}%<br>"
                f"AVG Price: ${row['acb_usd']:,.4f}<br>Current: ${row['price_usd']:,.4f}"
            )
        else:
            recovery = -g / (1 + g / 100)
            labels.append(f"+{recovery:.0f}%")
            hover_texts.append(
                f"<b>{row['name']}</b><br>Currently: {g:.1f}%<br>"
                f"Need: +{recovery:.1f}% to break-even<br>"
                f"AVG Price: ${row['acb_usd']:,.4f}<br>Current: ${row['price_usd']:,.4f}"
            )

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=df_plot["name"],
        x=df_plot["gain_pct"],
        orientation="h",
        marker=dict(color=bar_colors, opacity=0.9, line=dict(width=0)),
        hovertext=None if _priv else hover_texts,
        hoverinfo="skip" if _priv else "text",
    ))

    # Value labels at each bar's tip — skipped entirely (not blanked) under
    # privacy mode.
    if not _priv:
        for (_, row), label in zip(df_plot.iterrows(), labels):
            pct = row["gain_pct"]
            fig.add_annotation(
                x=pct, y=row["name"], xref="x", yref="y",
                text=label, showarrow=False,
                font=dict(size=10, family="IBM Plex Mono",
                          color="#00a37a" if pct >= 0 else "#c2410c"),
                xanchor="left" if pct >= 0 else "right",
                xshift=6 if pct >= 0 else -6,
            )

    # NOTE: add_vline's annotation_text=None does NOT suppress the label —
    # Plotly's annotation schema falls back to its own default text ("new
    # text") whenever any annotation_* kwarg is passed without a real
    # annotation_text. So when privacy mode is on we must omit every
    # annotation_* kwarg entirely rather than pass None/"" through it.
    _zero_line_kwargs = {} if _priv else dict(
        annotation_text="0%", annotation_position="top",
        annotation_font=dict(size=9, color="#666666", family="IBM Plex Mono"),
    )
    fig.add_vline(x=0, line_color="#999999", line_width=1.5, **_zero_line_kwargs)

    fig.update_layout(
        title=dict(
            text="Recovery Road  "
                 "<span style='font-size:11px;color:#888;'>bar = current return · label = % needed to recover</span>",
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="IBM Plex Mono", color="#555555", size=11),
        margin=dict(t=60, b=40, l=120, r=40),
        height=max(380, len(df_plot) * 38 + 80),
        xaxis=dict(
            title="Current return (%)",
            gridcolor="#eeeeee",
            color="#888888",
            ticksuffix="%",
            zeroline=False,
            showticklabels=not _priv,
        ),
        yaxis=dict(
            gridcolor="#eeeeee",
            color="#888888",
            showticklabels=not _priv,
        ),
        showlegend=False,
        bargap=0.3,
    )
    return fig



def risk_reward_chart(df, vol_data: dict = None):
    """
    Risk/Reward scatter.
    X = real 30d annualised volatility from yfinance.
    Y = gain_pct (return since purchase).
    Bubble size = portfolio weight (value_usd).
    """
    _priv = is_privacy_on()
    vol_data = vol_data or {}

    # Map holding ticker → vol key
    VOL_KEY_MAP = {
        "IBIT": "BTC",   # BTC ETF → use BTC vol
        "ETHA": "ETH",   # ETH ETF → use ETH vol
        "MSFT": "MSFT",
        "NVDA": "NVDA",
        "GLD":  "GLD",
        "SOL":  "SOL",
        "LINK": "LINK",
        "ENA":  "ENA",
        "WLD":  "WLD",
        "ONDO": "ONDO",
    }

    df_plot = df[(df["type"] != "cash") & (df["qty"] > 0)].copy()

    # Attach real volatility
    df_plot["vol_30d"] = df_plot["ticker"].map(
        lambda t: vol_data.get(VOL_KEY_MAP.get(t, t))
    )

    # Drop rows with no vol data — don't use fake proxy
    df_plot = df_plot[df_plot["vol_30d"].notna()].copy()
    if df_plot.empty:
        # Return empty figure with message if no vol data
        fig = go.Figure()
        fig.update_layout(
            paper_bgcolor="#ffffff",
            plot_bgcolor="#fafafa",
            height=440,
            annotations=[dict(
                text="Loading volatility data...",
                x=0.5, y=0.5, xref="paper", yref="paper",
                showarrow=False,
                font=dict(size=14, color="#888888", family="IBM Plex Mono"),
            )],
        )
        return fig

    ASSET_COLORS = {
        "stock":  "#4a9eff",
        "etf":    "#ffd700",
        "crypto": "#f7931a",
    }

    # Alternate each label above/below its bubble by x-rank (across ALL
    # holdings, not per asset-type trace) instead of a fixed "top center"
    # for every point. Holdings often cluster tightly in vol/return space
    # (e.g. SOL/ETHA/IBIT all ~60-70% vol, or ONDO stacked right above
    # ROSE) — giving x-neighbors opposite sides is a simple way to keep
    # their labels from landing on top of each other or the next bubble.
    _rank = df_plot["vol_30d"].rank(method="first").astype(int)
    _label_pos = {idx: ("top center" if r % 2 == 1 else "bottom center")
                  for idx, r in zip(df_plot.index, _rank)}

    fig = go.Figure()

    for atype in ["stock", "etf", "crypto"]:
        sub = df_plot[df_plot["type"] == atype]
        if sub.empty:
            continue

        color = ASSET_COLORS.get(atype, "#888888")
        type_label = {"stock": "Stock", "etf": "ETF/BTC/ETH", "crypto": "Crypto"}.get(atype, atype)
        max_val = df_plot["value_usd"].max()

        _rr_hover = (
            {"hoverinfo": "skip"} if _priv else {"hovertemplate": (
                "<b>%{text}</b><br>"
                "Return: %{y:+.1f}%<br>"
                "30d Vol: %{customdata[3]:.1f}%<br>"
                "Value: $%{customdata[0]:,.0f}<br>"
                "P&L: $%{customdata[1]:+,.0f}<br>"
                "Allocation: %{customdata[2]:.1f}%"
                "<extra></extra>"
            )}
        )

        fig.add_trace(go.Scatter(
            x=sub["vol_30d"],
            y=sub["gain_pct"],
            mode="markers+text",
            name=type_label,
            text=["" for _ in range(len(sub))] if _priv else sub["name"],
            textposition=[_label_pos[i] for i in sub.index],
            textfont=dict(size=11, family="IBM Plex Mono", color="#333333"),
            marker=dict(
                size=(sub["value_usd"] / max_val * 38 + 12).clip(12, 50),
                color=color,
                opacity=0.85,
                line=dict(width=2, color="#ffffff"),
            ),
            customdata=list(zip(
                sub["value_usd"],
                sub["gain_usd"],
                sub["alloc_pct"],
                sub["vol_30d"],
            )),
            **_rr_hover,
        ))

    # Quadrant lines
    # Y stays at an absolute 0% — "profitable or not" is meaningful on its
    # own, no need to compare against the rest of the portfolio.
    # X uses THIS portfolio's median 30d vol (not a fixed %) — a single
    # fixed cutoff would misclassify most crypto as "high risk" and most
    # stocks as "low risk" regardless of how they actually compare to each
    # other, and would drift stale as market-wide volatility rises or falls.
    # Median-of-what's-plotted always splits "riskier vs. calmer than a
    # typical holding in this book" correctly, whatever the mix.
    median_vol = df_plot["vol_30d"].median()
    fig.add_hline(y=0, line_color="#aaaaaa", line_width=1, line_dash="dot")
    fig.add_vline(x=median_vol, line_color="#aaaaaa", line_width=1, line_dash="dot")

    # Quadrant annotations — anchored to real data coordinates around the
    # median-vol / 0%-return divider (not the chart's paper-space corners),
    # so a label only sits over a point when that point genuinely qualifies.
    x_min, x_max = df_plot["vol_30d"].min(), df_plot["vol_30d"].max()
    y_min, y_max = df_plot["gain_pct"].min(), df_plot["gain_pct"].max()
    # Generous padding (was 3%) so the labels sit out at the chart's actual
    # corners rather than hugging the data — safe to push them out this far
    # because the median-vol / 0%-return divider lines (not label position)
    # are what actually determines which quadrant a bubble belongs to.
    x_pad = max((x_max - x_min) * 0.25, 3)
    y_pad = max((y_max - y_min) * 0.25, 8)
    left_x   = x_min - x_pad
    right_x  = x_max + x_pad
    top_y    = max(y_max + y_pad, y_pad)     # always stays on the >0% side
    bottom_y = min(y_min - y_pad, -y_pad)    # always stays on the <0% side

    fig.add_annotation(
        x=left_x, y=top_y, xref="x", yref="y",
        text="🏆 Low risk, high return",
        showarrow=False,
        font=dict(size=10, color="#007a5e", family="IBM Plex Mono"),
        xanchor="left", yanchor="top",
        bgcolor="rgba(212,245,238,0.7)", borderpad=4,
    )
    fig.add_annotation(
        x=right_x, y=top_y, xref="x", yref="y",
        text="⚡ High risk, high return",
        showarrow=False,
        font=dict(size=10, color="#8a6d00", family="IBM Plex Mono"),
        xanchor="right", yanchor="top",
        bgcolor="rgba(255,248,204,0.7)", borderpad=4,
    )
    fig.add_annotation(
        x=left_x, y=bottom_y, xref="x", yref="y",
        text="😴 Low risk, low return",
        showarrow=False,
        font=dict(size=10, color="#555555", family="IBM Plex Mono"),
        xanchor="left", yanchor="bottom",
        bgcolor="rgba(210,210,215,0.9)", borderpad=4,
    )
    fig.add_annotation(
        x=right_x, y=bottom_y, xref="x", yref="y",
        text="💀 High risk, high loss",
        showarrow=False,
        font=dict(size=10, color="#cc3300", family="IBM Plex Mono"),
        xanchor="right", yanchor="bottom",
        bgcolor="rgba(255,224,212,0.7)", borderpad=4,
    )

    fig.update_layout(
        title=dict(
            text="Risk / Reward  "
                 "<span style='font-size:11px;color:#888;'>"
                 "X = 30d annualised vol · Y = return since purchase · "
                 "bubble = portfolio weight · dashed lines = 0% return &amp; your median vol</span>",
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#fafafa",
        font=dict(family="IBM Plex Mono", color="#555555", size=11),
        margin=dict(t=70, b=70, l=70, r=30),
        height=460,
        xaxis=dict(
            title="30d Annualised Volatility (%)",
            gridcolor="#eeeeee",
            color="#888888",
            ticksuffix="%",
            zeroline=False,
            showticklabels=not _priv,
        ),
        yaxis=dict(
            title="Return since purchase (%)",
            gridcolor="#eeeeee",
            color="#888888",
            ticksuffix="%",
            zeroline=False,
            showticklabels=not _priv,
        ),
        legend=dict(
            font=dict(size=11, color="#555555"),
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            y=-0.15,
        ),
    )
    return fig


# ─── Historical PnL ──────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def fetch_historical_pnl(holdings_json: str, usdcad: float, _bust: str = ""):
    holdings = json.loads(holdings_json)

    dates = None
    portfolio_values = None

    for h in holdings:
        if h["type"] == "cash":
            continue
        ticker = h["ticker"]
        qty = h["qty"]
        htype = h["type"]

        close = None

        # Crypto tickers individually cross-checked live against CoinGecko
        # and confirmed their "-USD" yfinance ticker is the SAME coin (not a
        # symbol collision) stay on the fast/reliable yfinance path. Any
        # crypto ticker NOT in this verified whitelist skips yfinance
        # entirely and goes straight to CoinGecko instead — verified live
        # that yfinance can return NON-EMPTY, WRONG data for a crypto ticker
        # it doesn't actually carry instead of cleanly failing: bare "SUI"
        # silently resolves to an unrelated ~$112 stock (real SUI ~$1.26),
        # and even the "-USD" suffixed "JUP-USD" resolves to a ~$0.0004
        # unrelated asset (real JUP ~$0.37). A "try yfinance, fall back to
        # CoinGecko on failure" pattern can't catch a wrong SUCCESS, and
        # here that would silently corrupt the whole historical value line
        # for that position, not just one column.
        VERIFIED_CRYPTO_YF = {
            "SOL": "SOL-USD", "LINK": "LINK-USD", "ENA": "ENA-USD",
            "WLD": "WLD-USD", "ONDO": "ONDO-USD", "ROSE": "ROSE-USD",
        }
        if htype == "crypto" and ticker not in VERIFIED_CRYPTO_YF:
            cg_id = COINGECKO_MAP.get(ticker)
            if cg_id:
                try:
                    resp = requests.get(
                        f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                        f"?vs_currency=usd&days=35&interval=daily",
                        timeout=10,
                        headers=COINGECKO_HEADERS,
                    )
                    prices_list = resp.json().get("prices", [])
                    if len(prices_list) >= 2:
                        idx = pd.to_datetime([p[0] for p in prices_list], unit="ms").normalize()
                        close = pd.Series([p[1] for p in prices_list], index=idx)
                        close = close[~close.index.duplicated(keep="last")]
                except Exception:
                    pass
        else:
            TICKER_MAP = {
                "IBIT": "IBIT", "ETHA": "ETHA", "GLD": "GLD",
                "MSFT": "MSFT", "NVDA": "NVDA",
            }
            yf_ticker = VERIFIED_CRYPTO_YF.get(ticker) or TICKER_MAP.get(ticker, ticker)
            try:
                data = yf.download(yf_ticker, period="35d",
                                   interval="1d", progress=False, auto_adjust=True)
                if not data.empty:
                    close = data["Close"].squeeze()
            except Exception:
                pass

            # Fallback: CoinGecko if even a verified-good yfinance ticker
            # somehow came back empty this cycle (e.g. transient Yahoo
            # outage) — without this, that position was silently excluded
            # from the whole historical value line.
            if close is None and htype == "crypto":
                cg_id = COINGECKO_MAP.get(ticker)
                if cg_id:
                    try:
                        resp = requests.get(
                            f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart"
                            f"?vs_currency=usd&days=35&interval=daily",
                            timeout=10,
                            headers=COINGECKO_HEADERS,
                        )
                        prices_list = resp.json().get("prices", [])
                        if len(prices_list) >= 2:
                            idx = pd.to_datetime([p[0] for p in prices_list], unit="ms").normalize()
                            close = pd.Series([p[1] for p in prices_list], index=idx)
                            close = close[~close.index.duplicated(keep="last")]
                    except Exception:
                        pass

        if close is None:
            continue

        if dates is None:
            dates = close.index
            portfolio_values = close * qty
        else:
            common = dates.intersection(close.index)
            dates = common
            portfolio_values = portfolio_values.loc[common] + close.loc[common] * qty

    cash_usd = sum(h["qty"] for h in holdings if h["type"] == "cash")
    if portfolio_values is not None:
        portfolio_values = portfolio_values + cash_usd

    return dates, portfolio_values


def pnl_line_chart(dates, portfolio_values, total_cost):
    if dates is None or portfolio_values is None:
        return None

    _priv = is_privacy_on()
    values = list(portfolio_values.values)
    date_list = list(dates)
    cost_line = [total_cost] * len(values)

    fig = go.Figure()

    # Fill red (loss zone) — between portfolio line and cost line
    fig.add_trace(go.Scatter(
        x=date_list, y=cost_line,
        fill=None, line=dict(width=0, color="rgba(0,0,0,0)"),
        showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=date_list, y=values,
        fill="tonexty",
        fillcolor="rgba(255,107,53,0.12)",
        line=dict(width=0, color="rgba(0,0,0,0)"),
        showlegend=False, hoverinfo="skip",
    ))

    # Pre-calculate drawdown % for each date
    drawdowns = [(v - total_cost) / total_cost * 100 for v in values]
    drawdown_signs = ["+" if d >= 0 else "" for d in drawdowns]

    _portfolio_hover = (
        {"hoverinfo": "skip"} if _priv else {"hovertemplate": (
            "%{x|%b %d, %Y}<br>"
            "Value: $%{y:,.0f}<br>"
            "P&L: %{customdata[1]}<br>"
            "vs Cost: %{customdata[0]}"
            "<extra></extra>"
        )}
    )

    # Line portfolio value
    fig.add_trace(go.Scatter(
        x=date_list,
        y=values,
        name="Portfolio Value",
        line=dict(color="#f7931a", width=2.5),
        customdata=list(zip(
            [f"{s}{d:.1f}%" for s, d in zip(drawdown_signs, drawdowns)],
            [f"${v - total_cost:+,.0f}" for v in values],
        )),
        **_portfolio_hover,
    ))

    # Line cost basis — legend label is the commonly-overlooked spot: never
    # embed the dollar figure in it when privacy mode is on.
    _cost_hover = {"hoverinfo": "skip"} if _priv else {"hovertemplate": "Cost: $%{y:,.0f}<extra></extra>"}
    fig.add_trace(go.Scatter(
        x=date_list, y=cost_line,
        name="Cost Basis" if _priv else f"Cost Basis (${total_cost:,.0f})",
        line=dict(color="#ffffff", width=1.5, dash="dash"),
        **_cost_hover,
    ))

    fig.add_annotation(
        x=date_list[0],
        y=total_cost,
        text="Cost Basis" if _priv else f"Cost Basis: ${total_cost:,.0f}",
        showarrow=False,
        font=dict(size=12, color="#ffffff", family="IBM Plex Mono"),
        bgcolor="rgba(40,40,40,0.85)",
        bordercolor="#ffffff",
        borderwidth=1,
        borderpad=5,
        xanchor="left",
        yanchor="bottom",
    )

    # Calculate y-axis range to zoom in on the data
    min_val = min(min(values), total_cost) * 0.85
    max_val = max(max(values), total_cost) * 1.08

    fig.update_layout(
        title=dict(
            text="Portfolio Value vs Cost Basis",
            font=dict(color="#f7931a", size=13, family="IBM Plex Mono"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Mono", color="#7eb8d4", size=11),
        margin=dict(t=50, b=40, l=80, r=20),
        height=340,
        hovermode="x unified",
        xaxis=dict(
            gridcolor="#1e3a5f",
            color="#4a7a9b",
            showgrid=False,
        ),
        yaxis=dict(
            gridcolor="#222222",
            color="#4a7a9b",
            tickprefix="$",
            tickformat=",.0f",
            range=[min_val, max_val],  # zoom in — don't start from 0
            showticklabels=not _priv,
        ),
        legend=dict(
            font=dict(size=11, color="#cccccc"),
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            y=-0.15,
        ),
    )

    # Annotate current P&L
    current_val = values[-1]
    current_pnl = current_val - total_cost
    pnl_sign  = "+" if current_pnl >= 0 else ""
    pnl_color = "#00d4aa" if current_pnl >= 0 else "#ff6b35"
    pnl_pct   = current_pnl / total_cost * 100 if total_cost > 0 else 0

    if not _priv:
        fig.add_annotation(
            x=date_list[-1],
            y=current_val,
            text=f"  {pnl_sign}${current_pnl:,.0f} ({pnl_sign}{pnl_pct:.1f}%)",
            showarrow=False,
            font=dict(size=12, color=pnl_color, family="IBM Plex Mono"),
            xanchor="left",
            yanchor="middle",
        )

    return fig


@st.cache_data(ttl=3600)
def fetch_benchmark(start_date):
    try:
        btc = yf.download("BTC-USD", start=start_date,
                          interval="1d", progress=False, auto_adjust=True)
        sp500 = yf.download("SPY", start=start_date,
                            interval="1d", progress=False, auto_adjust=True)
        gold = yf.download("GLD", start=start_date,
                           interval="1d", progress=False, auto_adjust=True)
        return btc["Close"].squeeze(), sp500["Close"].squeeze(), gold["Close"].squeeze()
    except:
        return None, None, None


def pct_return_chart(dates, portfolio_values, btc_data, sp500_data, gold_data):
    if dates is None or portfolio_values is None:
        return None

    _priv = is_privacy_on()
    values = list(portfolio_values.values)
    date_list = list(dates)
    base = values[0]

    port_pct = [(v - base) / base * 100 for v in values]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=date_list, y=port_pct,
        name="My Portfolio",
        line=dict(color="#ff6b35", width=3),
        hoverinfo="skip" if _priv else None,
        hovertemplate=None if _priv else '%{x|%b %d}<br>Portfolio: %{y:+.1f}%<extra></extra>',
        fill='tozeroy',
        fillcolor='rgba(255,107,53,0.08)',
    ))

    if btc_data is not None:
        common_dates = [d for d in date_list if d in btc_data.index]
        if common_dates:
            btc_base = btc_data.loc[common_dates[0]]
            btc_pct = [(btc_data.loc[d] - btc_base) / btc_base * 100
                       for d in common_dates if d in btc_data.index]
            fig.add_trace(go.Scatter(
                x=common_dates, y=btc_pct,
                name="Bitcoin",
                line=dict(color="#f7931a", width=1.5),
                hoverinfo="skip" if _priv else None,
                hovertemplate=None if _priv else '%{x|%b %d}<br>BTC: %{y:+.1f}%<extra></extra>',
            ))

    if sp500_data is not None:
        common_dates = [d for d in date_list if d in sp500_data.index]
        if common_dates:
            sp_base = sp500_data.loc[common_dates[0]]
            sp_pct = [(sp500_data.loc[d] - sp_base) / sp_base * 100
                      for d in common_dates if d in sp500_data.index]
            fig.add_trace(go.Scatter(
                x=common_dates, y=sp_pct,
                name="S&P 500",
                line=dict(color="#4a9eff", width=1.5),
                hoverinfo="skip" if _priv else None,
                hovertemplate=None if _priv else '%{x|%b %d}<br>SPY: %{y:+.1f}%<extra></extra>',
            ))

    if gold_data is not None:
        common_dates = [d for d in date_list if d in gold_data.index]
        if common_dates:
            gold_base = gold_data.loc[common_dates[0]]
            gold_pct = [(gold_data.loc[d] - gold_base) / gold_base * 100
                        for d in common_dates if d in gold_data.index]
            fig.add_trace(go.Scatter(
                x=common_dates, y=gold_pct,
                name="Gold",
                line=dict(color="#ffd700", width=1.5),
                hoverinfo="skip" if _priv else None,
                hovertemplate=None if _priv else '%{x|%b %d}<br>Gold: %{y:+.1f}%<extra></extra>',
            ))

    fig.add_hline(y=0, line_color="#555555", line_width=1)

    fig.update_layout(
        title=dict(text="% Return vs Bitcoin & S&P 500",
                   font=dict(color="#f7931a", size=13, family="IBM Plex Mono")),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Mono", color="#7eb8d4", size=11),
        margin=dict(t=50, b=60, l=60, r=20),
        height=360,
        hovermode='x unified',
        xaxis=dict(gridcolor="#1e3a5f", color="#4a7a9b", showgrid=False),
        yaxis=dict(gridcolor="#222222", color="#4a7a9b", ticksuffix="%", showticklabels=not _priv),
        legend=dict(
            font=dict(size=11, color="#cccccc"),
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            y=-0.2,
            x=0,
            traceorder="normal",
        ),
    )
    return fig


# ─── Sidebar — edit portfolio ─────────────────────────────────────────────────
def generate_holdings_table(display_df, df):
    TH = ("padding:14px 12px;text-align:right;color:#f7931a;"
          "font-family:'Inter',sans-serif;font-size:11px;font-weight:600;"
          "text-transform:uppercase;letter-spacing:1.5px;white-space:nowrap;")
    TH_LEFT = TH.replace("text-align:right;", "text-align:left;")
    TH_SORT = TH + "cursor:pointer;"

    html = (
        "<style>"
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=IBM+Plex+Mono:wght@400;600;700&display=swap');"
        ".holdings-row:hover td:not(.target-hit) { background: #1a1a1a !important; }"
        "@media (max-width: 768px) {"
        "  .holdings-table { overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; }"
        "  .holdings-table table { min-width: 900px !important; }"
        "  .holdings-table td, .holdings-table th { padding: 8px 6px !important; font-size: 11px !important; }"
        "}"
        "</style>"
        '<div class="holdings-table" style="width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;">'
        '<table style="width:100%;border-collapse:collapse;font-family:\'IBM Plex Mono\',monospace;font-size:12px;">'
        "<thead>"
        f'<tr style="background:linear-gradient(135deg,#1a1a1a,#222);border-bottom:2px solid #f7931a;">'
        f'<th style="{TH_LEFT}">Asset</th>'
        f'<th style="{TH}">Price (USD)</th>'
        f'<th style="{TH_SORT}" data-sortable="true">24h %</th>'
        f'<th style="{TH}">Qty</th>'
        f'<th style="{TH}">AVG Price (USD)</th>'
        f'<th style="{TH_SORT}" data-sortable="true">Total Cost (USD)</th>'
        f'<th style="{TH_SORT}" data-sortable="true">Cost %</th>'
        f'<th style="{TH_SORT}" data-sortable="true">Value (USD)</th>'
        f'<th style="{TH_SORT}" data-sortable="true">Value (CAD)</th>'
        f'<th style="{TH_SORT}" data-sortable="true">Actual %</th>'
        f'<th style="{TH_SORT}" data-sortable="true">P&amp;L (USD)</th>'
        f'<th style="{TH}">Target 1</th>'
        f'<th style="{TH}">Target 2</th>'
        f'<th style="{TH}">Target 3</th>'
        "</tr></thead><tbody>"
    )

    DOT_COLOR = {"stock": "#4a9eff", "etf": "#ffd700", "crypto": "#f7931a", "cash": "#00d4aa"}
    TD  = "padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;color:#e0e0e0;"


    row_index = 0
    for _, row in display_df.iterrows():
        orig = df[df["ticker"] == row["Asset"]]
        if orig.empty:
            continue

        o         = orig.iloc[0]
        is_cash   = o["type"] == "cash"
        atype     = o["type"]
        gain_usd  = o["gain_usd"]
        gain_pct  = o["gain_pct"]
        alloc_pct = o["alloc_pct"]
        cost_alloc_pct = o["cost_alloc_pct"]
        target1   = o["target_pct"]
        target2   = o.get("target_pct_2", 0)
        target3   = o.get("target_pct_3", 0)
        chg_1d    = _safe_num(o.get("chg_1d_pct"))

        if chg_1d is None:
            chg_1d_html = '<span style="color:#444444;">—</span>'
        else:
            _c_color = mask_color("#00d4aa" if chg_1d >= 0 else "#ff6b35")
            _c_sign  = "+" if chg_1d >= 0 else ""
            chg_1d_html = f'<span style="color:{_c_color};font-weight:600;">{mask(f"{_c_sign}{chg_1d:.1f}%")}</span>'

        # Colored type dot
        dc  = DOT_COLOR.get(atype, "#888888")
        dot = (f'<span style="display:inline-block;width:7px;height:7px;border-radius:50%;'
               f'background:{dc};margin-right:8px;vertical-align:middle;"></span>')

        CASH_DASH = "padding:12px;text-align:right;color:#444444;font-family:'IBM Plex Mono',monospace;"
        CASH_PCT  = "padding:12px;text-align:right;color:#888888;font-family:'IBM Plex Mono',monospace;"
        if is_cash:
            html += (
                f'<tr class="holdings-row" style="background-color:#1a1510 !important;border-top:2px solid #333333;" data-original-index="{row_index}">'
                f'<td style="padding:12px;color:#f7931a;font-weight:700;font-family:\'IBM Plex Mono\',monospace;">{dot}{row["Asset"]}</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_PCT}">{mask(f"{cost_alloc_pct:.1f}%")}</td>'
                f'<td style="padding:12px;text-align:right;color:#ffffff;font-weight:600;font-family:\'IBM Plex Mono\',monospace;">{mask(row["Value (USD)"])}</td>'
                f'<td style="padding:12px;text-align:right;color:#ffffff;font-weight:600;font-family:\'IBM Plex Mono\',monospace;">{mask(row["Value (CAD)"])}</td>'
                f'<td style="{CASH_PCT}">{mask(f"{alloc_pct:.1f}%")}</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'<td style="{CASH_DASH}">—</td>'
                f'</tr>'
            )
        else:
            # P&L two-line
            pl_color = mask_color("#00d4aa" if gain_usd >= 0 else "#ff6b35")
            pl_sign  = "+" if gain_usd >= 0 else ""
            pl_html  = (
                f'<div style="color:{pl_color};font-weight:600;font-size:13px;">{mask(f"{pl_sign}${gain_usd:,.2f}")}</div>'
                f'<div style="color:{pl_color};font-size:11px;opacity:0.8;">{mask(f"({pl_sign}{gain_pct:.1f}%)")}</div>'
            )

            # Target cell styles (P&L thresholds — highlight when gain_pct
            # reaches target). The green "hit target" highlight is itself a
            # signal worth masking (it reveals the position is beating its
            # target), so it's suppressed too when privacy mode is on.
            def _t(target, label):
                base = "padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;"
                if is_privacy_on():
                    return base + f"color:{PRIVACY_NEUTRAL};", mask(label)
                if target <= 0:
                    return base + "color:#333333;", label
                elif gain_pct >= target:
                    return (base + "background:rgba(0,212,170,0.18) !important;"
                            "color:#00d4aa !important;font-weight:700;"), label
                else:
                    return base + "color:#555555;", label

            t1_style, t1_label = _t(target1, row["Target % 1"])
            t2_style, t2_label = _t(target2, row["Target % 2"])
            t3_style, t3_label = _t(target3, row["Target % 3"])

            row_bg = "#111111" if row_index % 2 == 0 else "#161616"
            html += (
                f'<tr class="holdings-row" style="background:{row_bg};transition:background 0.15s ease;" data-original-index="{row_index}">'
                f'<td style="padding:12px;border-bottom:1px solid #1e1e1e;font-weight:700;font-size:13px;color:#ffffff;">{dot}{row["Asset"]}</td>'
                f'<td style="padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;color:#ffffff;font-weight:600;">{row["Price (USD)"]}</td>'
                f'<td style="padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;">{chg_1d_html}</td>'
                f'<td style="{TD}">{mask(row["Qty"])}</td>'
                f'<td style="{TD}">{mask(row["AVG Price (USD)"])}</td>'
                f'<td style="{TD}">{mask(row["Total Cost (USD)"])}</td>'
                f'<td style="{TD}">{mask(f"{cost_alloc_pct:.1f}%")}</td>'
                f'<td style="padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;color:#ffffff;font-weight:600;">{mask(row["Value (USD)"])}</td>'
                f'<td style="{TD}">{mask(row["Value (CAD)"])}</td>'
                f'<td style="padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;color:#e0e0e0;">{mask(f"{alloc_pct:.1f}%")}</td>'
                f'<td style="position:static;padding:12px;text-align:right;border-bottom:1px solid #1e1e1e;">{pl_html}</td>'
                f'<td style="{t1_style}">{t1_label}</td>'
                f'<td style="{t2_style}">{t2_label}</td>'
                f'<td style="{t3_style}">{t3_label}</td>'
                f'</tr>'
            )
        row_index += 1

    html += (
        "</tbody></table></div>"
        "<script>"
        "(function() {"
        "const table = document.querySelector('.holdings-table table');"
        "if (!table) return;"
    )
    html += """
        let currentSortCol = null;
        let currentSortDir = 'none'; // 'none', 'desc', 'asc'
        const tbody = table.querySelector('tbody');
        const headers = table.querySelectorAll('thead th[data-sortable="true"]');

        function parseValue(text, headerIndex) {
            const allHeaders = Array.from(table.querySelectorAll('thead th'));
            const headerText = allHeaders[headerIndex].textContent.trim().replace(' ▼', '').replace(' ▲', '');
            if (headerText.includes('Value') || headerText.includes('P&L') || headerText.includes('Cost')) {
                const match = text.match(/[+-]?[\\d,]+\\.?\\d*/);
                return match ? parseFloat(match[0].replace(/,/g, '')) : 0;
            } else if (headerText.includes('%')) {
                const pct = parseFloat(text.replace('%', ''));
                return isNaN(pct) ? 0 : pct;
            }
            return 0;
        }

        headers.forEach((header) => {
            header.addEventListener('click', function() {
                const allHeaders = Array.from(table.querySelectorAll('thead th'));
                const colIndex = allHeaders.indexOf(header);
                if (currentSortCol === colIndex) {
                    if (currentSortDir === 'none') { currentSortDir = 'desc'; }
                    else if (currentSortDir === 'desc') { currentSortDir = 'asc'; }
                    else { currentSortDir = 'none'; }
                } else {
                    currentSortCol = colIndex;
                    currentSortDir = 'desc';
                }
                allHeaders.forEach(h => { h.textContent = h.textContent.replace(' ▼', '').replace(' ▲', ''); });
                if (currentSortDir === 'desc') { header.textContent += ' ▼'; }
                else if (currentSortDir === 'asc') { header.textContent += ' ▲'; }
                if (currentSortDir !== 'none') {
                    const rows = Array.from(tbody.querySelectorAll('tr'));
                    const cashRows = rows.filter(r => r.cells[0].textContent.trim().includes('CASH'));
                    const nonCashRows = rows.filter(r => !r.cells[0].textContent.trim().includes('CASH'));
                    nonCashRows.sort((a, b) => {
                        const aVal = parseValue(a.cells[colIndex].textContent.trim(), colIndex);
                        const bVal = parseValue(b.cells[colIndex].textContent.trim(), colIndex);
                        return currentSortDir === 'desc' ? bVal - aVal : aVal - bVal;
                    });
                    [...nonCashRows, ...cashRows].forEach(row => tbody.appendChild(row));
                } else {
                    const rows = Array.from(tbody.querySelectorAll('tr'));
                    rows.sort((a, b) => parseInt(a.dataset.originalIndex || 0) - parseInt(b.dataset.originalIndex || 0));
                    rows.forEach(row => tbody.appendChild(row));
                }
            });
        });
    })();
    (function() {
        function reportHeight() {
            const el = document.querySelector('.holdings-table');
            if (!el) return;
            const h = el.getBoundingClientRect().height;
            document.body.style.height = h + 'px';
            document.documentElement.style.height = h + 'px';
        }
        reportHeight();
        window.addEventListener('load', reportHeight);
        setTimeout(reportHeight, 300);
        setTimeout(reportHeight, 800);
    })();
    </script>"""

    return html


def generate_trade_journal_table_light(journal_rows, prices, calc_pnl):
    """RENDER-ONLY. Single HTML <table> for the Trade Journal — same
    STRUCTURE as generate_holdings_table() (one <table>/<thead>/<tbody>,
    one scroll container) so header and rows scroll together as one block
    on mobile instead of each row scrolling independently. Colors/fonts/
    padding are the Trade Journal's light theme, sized up (bigger padding/
    font than the old cramped per-row version) to read clearly instead of
    feeling tiny.

    Rendered via st.markdown(unsafe_allow_html=True), NOT components.html()
    — unlike Holdings (which needs components.html for its click-to-sort
    JS to actually execute), this table has no JS of its own, and
    components.html's iframe sandbox (confirmed live: "sandbox=... "
    with neither allow-top-navigation nor allow-top-navigation-by-user-
    activation set) silently blocks the delete link's target="_top"
    navigation — the click does nothing, no error anywhere the user can
    see. st.markdown renders straight into the main page instead, so a
    plain <a href="?del_trade=ID"> navigates normally with no sandbox to
    escape from. The actual delete is performed by main() reading
    st.query_params — this function only builds the link's href string.

    Pure function: takes data in, returns an HTML string. Never calls
    save_portfolio(), never writes to portfolio.json or the Google Sheet,
    never assigns to portfolio["trades"]/["holdings"], never mutates
    journal_rows/prices or any other argument — only reads from them.
    `calc_pnl` is the caller's existing P&L calculator, invoked as-is.
    """
    STRATEGY_COLOR = {
        "dca":         "#4a9eff",
        "rebalance":   "#f7931a",
        "momentum":    "#ab47bc",
        "fundamental": "#00d4aa",
        "other":       "#888888",
    }

    # Matches Holdings' own sizing exactly (TH 14px/12px padding, 11px font;
    # TD 12px padding, 12px font via the table-level font-size below). No
    # table-layout:fixed/colgroup: that fixed-width scheme existed only so
    # separate per-row mini-tables would still line up as columns; with one
    # real <table> now, auto layout lets columns size to their content.
    TH = ("padding:14px 12px; border:1px solid #e0e0e0; font-size:11px; "
          "font-family:'IBM Plex Mono',monospace; background:#f5f5f5; "
          "color:#1a1a1a; font-weight:700; white-space:nowrap; "
          "vertical-align:middle; line-height:1.4; box-sizing:border-box;")

    html = (
        "<style>"
        "@media (max-width: 768px) {"
        "  .tj-table-wrap { overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; }"
        "  .tj-table-wrap table { min-width: 1200px !important; }"
        "}"
        "</style>"
        '<div class="tj-table-wrap" style="width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch;">'
        '<table style="width:100%;border-collapse:collapse;font-family:\'IBM Plex Mono\',monospace;font-size:12px;">'
        '<thead><tr>'
        f'<th style="{TH} text-align:left;">Date</th>'
        f'<th style="{TH} text-align:left;">Ticker</th>'
        f'<th style="{TH} text-align:left;">Action</th>'
        f'<th style="{TH} text-align:right;">Qty</th>'
        f'<th style="{TH} text-align:right;">Price (USD)</th>'
        f'<th style="{TH} text-align:right;">Total (USD)</th>'
        f'<th style="{TH} text-align:right;">P&amp;L (USD)</th>'
        f'<th style="{TH} text-align:left;">Strategy</th>'
        f'<th style="{TH} text-align:left;">Funding</th>'
        f'<th style="{TH} text-align:center;"></th>'
        '</tr></thead><tbody>'
    )

    for idx, t in enumerate(journal_rows):
        row_bg = "#ffffff" if idx % 2 == 0 else "#f9f9f9"
        TD = (f"padding:12px; border:1px solid #e0e0e0; font-size:12px; "
              f"font-family:'IBM Plex Mono',monospace; background:{row_bg}; color:#1a1a1a; "
              f"vertical-align:middle; line-height:1.4; box-sizing:border-box;")

        if t["action"] == "BUY":
            action_html = '<span style="background:#d4f5ee;color:#007a5e;padding:3px 10px;border-radius:4px;font-weight:600;">BUY</span>'
        else:
            action_html = '<span style="background:#ffe0d4;color:#cc3300;padding:3px 10px;border-radius:4px;font-weight:600;">SELL</span>'

        strat = t.get("strategy", "other")
        strat_color = STRATEGY_COLOR.get(strat, "#888888")
        strat_html = f'<span style="color:{strat_color};">{strat}</span>'

        funding = t.get("funding", "cash") or "cash"
        funding_html = (
            '<span style="color:#00d4aa;">💰 cash</span>' if funding == "cash"
            else '<span style="color:#ab47bc;">🌐 external</span>'
        )

        pnl_usd, pnl_pct = calc_pnl(t, prices)
        if pnl_usd is None:
            pnl_html = f'<td style="{TD} text-align:right; color:#999;">—</td>'
        else:
            # Same green/red for both $ and % now — weight carries the
            # distinction instead: $ bold, % light.
            pnl_color = mask_color("#00d4aa" if pnl_usd >= 0 else "#ff6b35")
            pnl_sign  = "+" if pnl_usd >= 0 else "-"
            _amt_str = f"{pnl_sign}${abs(pnl_usd):,.2f}"
            _pct_html = ""
            if pnl_pct is not None:
                pct_sign = "+" if pnl_pct >= 0 else "-"
                _pct_str = f" ({pct_sign}{abs(pnl_pct):.1f}%)"
                _pct_html = f'<span style="font-weight:300;">{mask(_pct_str)}</span>'
            pnl_html = (
                f'<td style="{TD} text-align:right; color:{pnl_color};">'
                f'<span style="font-weight:700;">{mask(_amt_str)}</span>'
                f'{_pct_html}'
                f'</td>'
            )

        _qty_str    = f'{t["qty"]:.4f}'
        _total_str  = f'${t["total_usd"]:,.2f}'
        _qty_text   = mask(_qty_str)
        _total_text = mask(_total_str)

        _del_html = (
            f'<td style="{TD} text-align:center;">'
            # No target="_top" — this table now renders via st.markdown
            # directly into the main page (see the function's docstring),
            # not inside a components.html() iframe, so there's no
            # sandboxed frame to escape from; a plain same-page navigation
            # works.
            f'<a href="?del_trade={t["id"]}" '
            f'style="text-decoration:none;font-size:13px;line-height:1.4;" '
            f'title="Delete this trade" '
            f'onclick="return confirm(\'Delete this trade?\');">🗑</a>'
            f'</td>'
        )

        html += (
            '<tr>'
            f'<td style="{TD} text-align:left;">{t["date"]}</td>'
            f'<td style="{TD} text-align:left; font-weight:700;">{t["ticker"]}</td>'
            f'<td style="{TD} text-align:left;">{action_html}</td>'
            f'<td style="{TD} text-align:right;">{_qty_text}</td>'
            f'<td style="{TD} text-align:right;">${t["price_usd"]:,.4f}</td>'
            f'<td style="{TD} text-align:right;">{_total_text}</td>'
            + pnl_html +
            f'<td style="{TD} text-align:left;">{strat_html}</td>'
            f'<td style="{TD} text-align:left;">{funding_html}</td>'
            + _del_html +
            '</tr>'
        )

    html += "</tbody></table></div>"
    return html


def _is_duplicate_submit(guard_key: str, cooldown_sec: float = 3.0) -> bool:
    """True if the action under `guard_key` was already processed within
    the last `cooldown_sec` seconds — guards every Buy/Sell/Add Cash/
    Withdraw/Add Asset button against a double-click or rapid double form
    submission (slow network, an impatient second click before the page
    finishes its rerun) silently applying the same trade twice. This is a
    real, if rare, way a position's qty can end up inflated relative to
    its cost basis without any single obviously-wrong write — found while
    investigating a holding whose quantity had drifted to roughly 3x what
    it should have been while its total cost stayed close to correct."""
    now = time.time()
    last = st.session_state.get(guard_key, 0)
    if now - last < cooldown_sec:
        return True
    st.session_state[guard_key] = now
    return False


def make_trade_record(ticker, action, qty, price_usd, date, strategy,
                       notes="", emotion="neutral", fees_usd=0.0, realized_pnl=None,
                       funding="cash"):
    """Build a single Trade Journal record with the schema shared across
    every place a trade gets logged (BUY/SELL confirm, Add New Asset).
    funding: "cash" (deducted from the CASH holding) or "external" (money
    from outside the portfolio, CASH untouched). SELL trades always keep
    the default "cash" since proceeds are always added to CASH."""
    return {
        "id":           str(uuid.uuid4()),
        "date":         str(date),
        "ticker":       ticker.upper(),
        "action":       action,
        "qty":          qty,
        "price_usd":    price_usd,
        "total_usd":    qty * price_usd,
        "fees_usd":     fees_usd,
        "notes":        notes,
        "emotion":      emotion,
        "strategy":     strategy,
        "realized_pnl": realized_pnl,
        "funding":      funding,
    }


# ─── Sidebar — edit portfolio ─────────────────────────────────────────────────
def sidebar_editor(portfolio, prices):
    # Force reload button. Only clears what's needed to force a fresh
    # portfolio read (portfolio_cache/_cache_time -> load_portfolio() takes
    # the GSheet branch again) instead of a blanket st.session_state.clear()
    # — that used to wipe EVERY widget key, including the Cash Add/Withdraw
    # number_inputs below. If the browser still had a pending value-changed
    # event for one of those widgets, Streamlit fires its on_change
    # callback using the just-cleared session_state BEFORE this script body
    # gets a chance to re-seed the defaults a few lines down, so the
    # callback's own st.session_state[f"v_usd_{tkr}"] read raised a
    # KeyError and crashed the whole page (reported by the user right
    # after clicking this exact button). Also preserves unrelated state
    # like privacy_mode instead of silently resetting it on every reload.
    if st.sidebar.button("🔄 Reload from Google Sheet",
                         use_container_width=True,
                         type="primary"):
        st.session_state.pop("portfolio_cache", None)
        st.session_state.pop("_cache_time", None)
        st.session_state["_gsheet_reload"] = True
        st.cache_data.clear()
        st.rerun()

    st.sidebar.markdown("---")

    st.sidebar.markdown("## ⚙️ Portfolio Settings")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Holdings")
    if is_privacy_on():
        st.sidebar.caption("🔒 Privacy mode is on — figures are hidden.")

    SIDEBAR_DOT = {
        "stock":  "🔵",
        "etf":    "🟡",
        "crypto": "🟠",
        "cash":   "🟢",
    }

    _sorted_holdings = sort_holdings(portfolio["holdings"])
    updated_holdings = []
    for h in _sorted_holdings:
        tkr = h["ticker"].upper()
        _dot = SIDEBAR_DOT.get(h.get("type", "crypto"), "⚪")
        with st.sidebar.expander(f"{_dot}  {h['ticker']}", expanded=False):
            if h.get("type") == "cash":
                usdcad_rate = prices.get("USDCAD", portfolio.get("usd_cad_rate", 1.38))

                # Seed session_state defaults from saved qty (USD amount)
                if f"v_usd_{tkr}" not in st.session_state:
                    st.session_state[f"v_usd_{tkr}"] = 0.0
                if f"v_cad_{tkr}" not in st.session_state:
                    st.session_state[f"v_cad_{tkr}"] = 0.0

                # .get(..., 0.0) rather than direct indexing: Streamlit can
                # invoke a widget's on_change using a just-cleared
                # session_state before this run's own seeding code above
                # re-populates it (see the Reload button's comment) — a
                # missing key here should degrade to 0.0, not crash the page.
                def _on_usd_change(tkr=tkr, rate=usdcad_rate):
                    st.session_state[f"v_cad_{tkr}"] = st.session_state.get(f"v_usd_{tkr}", 0.0) * rate

                def _on_cad_change(tkr=tkr, rate=usdcad_rate):
                    st.session_state[f"v_usd_{tkr}"] = st.session_state.get(f"v_cad_{tkr}", 0.0) / rate

                _current_cash = float(h["qty"])
                st.caption(f"Current cash: {mask(f'${_current_cash:,.2f}')}")
                if is_privacy_on():
                    st.text_input("Add Amount (USD)", value="••••", disabled=True, key=f"v_usd_disp_{tkr}")
                    st.text_input("Add Amount (CAD)", value="••••", disabled=True, key=f"v_cad_disp_{tkr}")
                else:
                    st.number_input("Add Amount (USD)", min_value=0.0, format="%.2f",
                                    key=f"v_usd_{tkr}", on_change=_on_usd_change)
                    st.number_input("Add Amount (CAD)", min_value=0.0, format="%.2f",
                                    key=f"v_cad_{tkr}", on_change=_on_cad_change)

                if st.button("💵 Add Cash", key=f"save_cash_{tkr}"):
                    if _is_duplicate_submit(f"_addcash_guard_{tkr}"):
                        st.warning("⏳ Already processing that — give it a moment before clicking again.")
                    else:
                        _add_amount = st.session_state[f"v_usd_{tkr}"]
                        fresh = load_portfolio()
                        for holding in fresh["holdings"]:
                            if holding["type"] == "cash":
                                holding["qty"] = float(holding["qty"]) + _add_amount
                                break
                        fresh.setdefault("trades", []).append({
                            "id":           str(uuid.uuid4()),
                            "date":         str(datetime.now().date()),
                            "ticker":       "CASH",
                            "action":       "BUY",
                            "qty":          _add_amount,
                            "price_usd":    1.0,
                            "total_usd":    _add_amount,
                            "fees_usd":     0.0,
                            "notes":        "Cash deposit",
                            "emotion":      "neutral",
                            "strategy":     "other",
                            "realized_pnl": None,
                        })
                        save_portfolio(fresh)
                        st.session_state["portfolio_cache"] = fresh
                        st.session_state[f"v_usd_{tkr}"] = 0.0
                        st.session_state[f"v_cad_{tkr}"] = 0.0
                        st.success(f"✅ +{mask(f'${_add_amount:,.2f}')} added to Cash · Total: {mask(f'${_current_cash + _add_amount:,.2f}')}")
                        st.rerun()

                st.markdown("---")
                # ── Withdraw Cash ──
                if f"wd_usd_{tkr}" not in st.session_state:
                    st.session_state[f"wd_usd_{tkr}"] = 0.0
                if f"wd_cad_{tkr}" not in st.session_state:
                    st.session_state[f"wd_cad_{tkr}"] = 0.0

                # Same defensive .get() as the Add Cash callbacks above.
                def _on_wd_usd_change(tkr=tkr, rate=usdcad_rate):
                    st.session_state[f"wd_cad_{tkr}"] = st.session_state.get(f"wd_usd_{tkr}", 0.0) * rate

                def _on_wd_cad_change(tkr=tkr, rate=usdcad_rate):
                    st.session_state[f"wd_usd_{tkr}"] = st.session_state.get(f"wd_cad_{tkr}", 0.0) / rate

                if is_privacy_on():
                    st.text_input("Withdraw Amount (USD)", value="••••", disabled=True, key=f"wd_usd_disp_{tkr}")
                    st.text_input("Withdraw Amount (CAD)", value="••••", disabled=True, key=f"wd_cad_disp_{tkr}")
                else:
                    st.number_input("Withdraw Amount (USD)", min_value=0.0, format="%.2f",
                                    key=f"wd_usd_{tkr}", on_change=_on_wd_usd_change)
                    st.number_input("Withdraw Amount (CAD)", min_value=0.0, format="%.2f",
                                    key=f"wd_cad_{tkr}", on_change=_on_wd_cad_change)

                if st.button("💸 Withdraw Cash", key=f"withdraw_cash_{tkr}"):
                    _wd_amount = st.session_state[f"wd_usd_{tkr}"]
                    if _is_duplicate_submit(f"_wdcash_guard_{tkr}"):
                        st.warning("⏳ Already processing that — give it a moment before clicking again.")
                    elif _wd_amount <= 0:
                        st.error("Enter a withdrawal amount greater than 0.")
                    elif _wd_amount > _current_cash:
                        st.error(f"Insufficient cash. Available: {mask(f'${_current_cash:,.2f}')}")
                    else:
                        fresh = load_portfolio()
                        for holding in fresh["holdings"]:
                            if holding["type"] == "cash":
                                holding["qty"] = max(0.0, float(holding["qty"]) - _wd_amount)
                                break
                        fresh.setdefault("trades", []).append({
                            "id":           str(uuid.uuid4()),
                            "date":         str(datetime.now().date()),
                            "ticker":       "CASH",
                            "action":       "SELL",
                            "qty":          _wd_amount,
                            "price_usd":    1.0,
                            "total_usd":    _wd_amount,
                            "fees_usd":     0.0,
                            "notes":        "Cash withdrawal",
                            "emotion":      "neutral",
                            "strategy":     "other",
                            "realized_pnl": 0.0,
                        })
                        save_portfolio(fresh)
                        st.session_state["portfolio_cache"] = fresh
                        st.session_state[f"wd_usd_{tkr}"] = 0.0
                        st.session_state[f"wd_cad_{tkr}"] = 0.0
                        st.success(f"✅ -{mask(f'${_wd_amount:,.2f}')} withdrawn · Remaining: {mask(f'${_current_cash - _wd_amount:,.2f}')}")
                        st.rerun()

                updated_holdings.append({
                    "name": h["name"], "ticker": h["ticker"], "type": "cash",
                    "qty": float(h["qty"]), "acb_usd": 1.0,
                    "target_pct": h.get("target_pct", 0),
                    "target_pct_2": h.get("target_pct_2", 0),
                    "target_pct_3": h.get("target_pct_3", 0),
                    "fixed_pct": h.get("fixed_pct", 0),
                })
            else:
                st.text_input("Asset", value=h["ticker"], key=f"as_{tkr}", disabled=True)
                asset = h["ticker"]
                _type_opts = ["stock", "etf", "crypto"]
                _cur_type  = h.get("type", "crypto")
                if _cur_type not in _type_opts:
                    _cur_type = "crypto"
                selected_type = st.selectbox("Type", _type_opts,
                                             index=_type_opts.index(_cur_type),
                                             key=f"type_{tkr}")

                # ── Input 1: Quantity ──
                if is_privacy_on():
                    st.text_input("Quantity", value="••••", disabled=True, key=f"qty_disp_{tkr}")
                    qty = float(h["qty"])
                else:
                    qty = st.number_input(
                        "Quantity",
                        value=float(h["qty"]),
                        min_value=0.0,
                        key=f"qty_{tkr}",
                        format="%.4f",
                    )

                # ── Input 2: Total Cost = money you actually paid ──
                # Default = saved qty × saved acb (not market value)
                default_cost = round(float(h["qty"]) * float(h["acb_usd"]), 2)
                if is_privacy_on():
                    st.text_input("Total Cost (USD)", value="••••", disabled=True, key=f"v_disp_{tkr}",
                                  help="Total money you paid to buy this position")
                    total_cost = default_cost
                else:
                    total_cost = st.number_input(
                        "Total Cost (USD)",
                        value=default_cost,
                        min_value=0.0,
                        key=f"v_{tkr}",
                        format="%.2f",
                        help="Total money you paid to buy this position",
                    )

                # ── Auto-calculate AVG Price ──
                if qty > 0 and total_cost > 0:
                    acb = round(total_cost / qty, 8)
                else:
                    acb = float(h["acb_usd"])


                tgt    = st.number_input("Target % 1", value=float(h.get("target_pct", 0)),
                                         min_value=0.0, max_value=100.0, key=f"t_{tkr}", format="%.1f")
                tgt2   = st.number_input("Target % 2", value=float(h.get("target_pct_2", 0)),
                                         min_value=0.0, max_value=100.0, key=f"t2_{tkr}", format="%.1f")
                tgt3   = st.number_input("Target % 3", value=float(h.get("target_pct_3", 0)),
                                         min_value=0.0, max_value=100.0, key=f"t3_{tkr}", format="%.1f")

                # ── Save direct edits ──
                if st.button("💾 Save Changes", key=f"save_{tkr}"):
                    fresh = load_portfolio()
                    for holding in fresh["holdings"]:
                        if holding["ticker"] == h["ticker"]:
                            holding["qty"]          = qty
                            holding["acb_usd"]      = acb
                            holding["fixed_pct"]    = float(h.get("fixed_pct", 0))
                            holding["target_pct"]   = tgt
                            holding["target_pct_2"] = tgt2
                            holding["target_pct_3"] = tgt3
                            holding["type"]         = selected_type
                            break
                    save_portfolio(fresh)
                    # Force reload from GSheet on next run
                    st.session_state.pop("portfolio_cache", None)
                    st.session_state["_gsheet_reload"] = True
                    for key in [f"qty_{tkr}", f"v_{tkr}", f"t_{tkr}",
                                f"t2_{tkr}", f"t3_{tkr}"]:
                        st.session_state.pop(key, None)
                    acb_fmt = f"${acb:,.4f}" if acb < 1 else f"${acb:,.2f}"
                    _qty_fmt = mask(f"{qty:.4f}")
                    _acb_fmt_text = mask(acb_fmt)
                    st.success(
                        f"✅ {h['ticker']} saved! "
                        f"Qty: {_qty_fmt} · AVG: {_acb_fmt_text}"
                    )
                    st.rerun()

                st.markdown("---")
                st.markdown("### BUY / SELL")

                buy_tab, sell_tab = st.tabs(["🟢 BUY", "🔴 SELL"])

                buy_price = 0.0
                buy_qty = 0.0
                sell_price = 0.0
                sell_qty = 0.0

                with buy_tab:
                    buy_price = st.number_input("Buy Price (USD)", min_value=0.0,
                                                key=f"buy_price_{tkr}", format="%.2f")
                    buy_qty = st.number_input("Buy Quantity", min_value=0.0,
                                              key=f"buy_qty_{tkr}", format="%.2f")
                    _saved_qty = qty  # use current input qty
                    _saved_acb = acb  # use auto-calculated acb
                    new_qty_preview = _saved_qty + buy_qty
                    new_avg_preview = (_saved_qty * _saved_acb + buy_qty * buy_price) / new_qty_preview if new_qty_preview > 0 else _saved_acb

                    _buy_total_preview = mask(f"${buy_price * buy_qty:,.2f}")
                    _new_qty_preview_text = mask(f"{new_qty_preview:.4f}")
                    _new_avg_preview_text = mask(f"${new_avg_preview:,.4f}")
                    st.markdown(f"<span style='color:#cccccc;font-size:12px;'>• Total Cost: <b>{_buy_total_preview}</b></span>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#cccccc;font-size:12px;'>• New Quantity: <b>{_new_qty_preview_text}</b></span>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#cccccc;font-size:12px;'>• New Avg Price: <b>{_new_avg_preview_text}</b></span>", unsafe_allow_html=True)

                    buy_date     = st.date_input("Date", value=datetime.now().date(),
                                                  key=f"buy_date_{tkr}")
                    buy_strategy = st.selectbox("Strategy",
                                                ["dca", "rebalance", "momentum", "fundamental", "other"],
                                                key=f"buy_strategy_{tkr}")
                    buy_fund = st.radio("Funding Source", ["cash", "external"],
                                        format_func=lambda v: "From CASH" if v == "cash" else "External Funds",
                                        horizontal=True, key=f"buy_fund_{tkr}")

                    if st.button("✅ Confirm Buy", key=f"buy_confirm_{tkr}"):
                        if _is_duplicate_submit(f"_buy_guard_{tkr}"):
                            st.warning("⏳ Already processing that — give it a moment before clicking again.")
                        elif buy_qty > 0:
                            # Load fresh from disk to avoid stale data
                            fresh = load_portfolio()

                            _buy_total = buy_price * buy_qty
                            _funding   = buy_fund

                            # Validate CASH balance up front — never silently clamp
                            if _funding == "cash":
                                _cash_bal = next(
                                    (float(c["qty"]) for c in fresh["holdings"] if c["ticker"].upper() == "CASH"),
                                    0.0,
                                )
                                if _buy_total > _cash_bal:
                                    _cash_bal_text = mask(f"${_cash_bal:,.2f}")
                                    _buy_total_text = mask(f"${_buy_total:,.2f}")
                                    st.error(
                                        f"❌ Insufficient CASH: balance is {_cash_bal_text}, "
                                        f"need {_buy_total_text}. Choose \"External Funds\" if buying with other money."
                                    )
                                    st.stop()

                            # Find and update the holding in fresh data
                            new_qty = buy_qty
                            new_acb = buy_price
                            for holding in fresh["holdings"]:
                                if holding["ticker"] == h["ticker"]:
                                    old_qty  = holding["qty"]
                                    old_acb  = holding["acb_usd"]
                                    new_qty  = old_qty + buy_qty
                                    new_acb  = (old_qty * old_acb + buy_qty * buy_price) / new_qty
                                    holding["qty"]     = new_qty
                                    holding["acb_usd"] = new_acb
                                    break

                            # Deduct buy cost from CASH — only when funded from CASH
                            if _funding == "cash":
                                for _ch in fresh["holdings"]:
                                    if _ch["ticker"].upper() == "CASH":
                                        _ch["qty"] = float(_ch["qty"]) - _buy_total
                                        break

                            fresh.setdefault("trades", []).append(make_trade_record(
                                ticker=h["ticker"], action="BUY", qty=buy_qty,
                                price_usd=buy_price, date=buy_date, strategy=buy_strategy,
                                funding=_funding,
                            ))

                            save_portfolio(fresh)
                            for key in [f"v_{tkr}", f"buy_price_{tkr}", f"buy_qty_{tkr}",
                                        f"sell_price_{tkr}", f"sell_qty_{tkr}"]:
                                st.session_state.pop(key, None)
                            st.session_state["portfolio_cache"] = fresh
                            _buy_qty_text = mask(f"{buy_qty:.2f}")
                            _new_qty_text = mask(f"{new_qty:.4f}")
                            st.success(f"✅ Bought {_buy_qty_text} {h['ticker']} @ ${buy_price:.2f} | New Qty: {_new_qty_text}")
                            st.rerun()
                        else:
                            st.error("Enter a buy quantity greater than 0.")

                with sell_tab:
                    sell_price = st.number_input("Sell Price (USD)", min_value=0.0,
                                                 key=f"sell_price_{tkr}", format="%.2f")
                    sell_qty = st.number_input("Sell Quantity", min_value=0.0,
                                               key=f"sell_qty_{tkr}", format="%.2f")
                    total_proceeds = sell_price * sell_qty
                    realized_pl = (sell_price - acb) * sell_qty
                    new_qty_sell = qty - sell_qty

                    if sell_qty > qty:
                        st.error("Sell quantity cannot exceed current quantity")

                    st.write(f"• Total Proceeds: {mask(f'${total_proceeds:,.2f}')}")
                    st.write(f"• Realized P&L: {mask(f'${realized_pl:,.2f}')}")
                    st.write(f"• New Quantity: {mask(f'{new_qty_sell:.4f}')}")
                    st.write(f"• AVG Price (USD): {mask(f'${acb:,.4f}')}")

                    sell_date     = st.date_input("Date", value=datetime.now().date(),
                                                   key=f"sell_date_{tkr}")
                    sell_strategy = st.selectbox("Strategy",
                                                  ["dca", "rebalance", "momentum", "fundamental", "other"],
                                                  key=f"sell_strategy_{tkr}")

                    if st.button("✅ Confirm Sell", key=f"sell_confirm_{tkr}"):
                        if _is_duplicate_submit(f"_sell_guard_{tkr}"):
                            st.warning("⏳ Already processing that — give it a moment before clicking again.")
                        elif sell_qty <= 0:
                            st.error("Enter a sell quantity greater than 0.")
                        else:
                            # Load fresh from disk
                            fresh = load_portfolio()

                            # Find and update holding
                            realized_pnl = 0.0
                            for holding in fresh["holdings"]:
                                if holding["ticker"] == h["ticker"]:
                                    if sell_qty > holding["qty"]:
                                        st.error("Sell quantity cannot exceed current quantity")
                                        st.stop()
                                    realized_pnl = (sell_price - holding["acb_usd"]) * sell_qty
                                    holding["qty"] -= sell_qty
                                    break

                            # Add sell proceeds to CASH
                            _sell_total = sell_price * sell_qty
                            for _ch in fresh["holdings"]:
                                if _ch["ticker"].upper() == "CASH":
                                    _ch["qty"] = float(_ch["qty"]) + _sell_total
                                    break

                            fresh.setdefault("trades", []).append({
                                "id":           str(uuid.uuid4()),
                                "date":         str(sell_date),
                                "ticker":       h["ticker"].upper(),
                                "action":       "SELL",
                                "qty":          sell_qty,
                                "price_usd":    sell_price,
                                "total_usd":    sell_price * sell_qty,
                                "fees_usd":     0.0,
                                "notes":        "",
                                "emotion":      "neutral",
                                "strategy":     sell_strategy,
                                "realized_pnl": realized_pnl,
                                "funding":      "cash",
                            })

                            save_portfolio(fresh)
                            for key in [f"v_{tkr}", f"buy_price_{tkr}", f"buy_qty_{tkr}",
                                        f"sell_price_{tkr}", f"sell_qty_{tkr}"]:
                                st.session_state.pop(key, None)
                            st.session_state["portfolio_cache"] = fresh
                            pnl_sign = "+" if realized_pnl >= 0 else ""
                            _sell_qty_text = mask(f"{sell_qty:.2f}")
                            _sell_pnl_text = mask(f"{pnl_sign}${realized_pnl:,.2f}")
                            st.success(f"✅ Sold {_sell_qty_text} {h['ticker']} @ ${sell_price:.2f} | P&L: {_sell_pnl_text}")
                            st.rerun()

                # ── Delete Asset ──
                st.markdown("---")
                if st.button(f"🗑 Remove {h['ticker']} from portfolio",
                             key=f"del_asset_{tkr}",
                             help="Remove asset — proceeds & realized P&L pulled from Trade Journal"):
                    fresh = load_portfolio()
                    _ticker = h["ticker"].upper()
                    _sell_trades = [
                        t for t in fresh.get("trades", [])
                        if t["ticker"].upper() == _ticker
                        and t["action"] == "SELL"
                    ]

                    # Sum realized P&L from all SELL trades (proceeds already in CASH)
                    _ticker_realized = sum(
                        float(t.get("realized_pnl") or 0)
                        for t in _sell_trades
                        if t.get("realized_pnl") is not None
                    )

                    # Accumulate realized P&L in meta
                    fresh["realized_pnl_total"] = float(
                        fresh.get("realized_pnl_total", 0) or 0
                    ) + _ticker_realized

                    # Remove asset from holdings
                    fresh["holdings"] = [
                        x for x in fresh["holdings"]
                        if x["ticker"].upper() != _ticker
                    ]

                    save_portfolio(fresh)
                    st.session_state["portfolio_cache"] = fresh
                    st.session_state["_gsheet_reload"] = True
                    _pnl_sign = "+" if _ticker_realized >= 0 else ""
                    _ticker_realized_text = mask(f"{_pnl_sign}${_ticker_realized:,.2f}")
                    st.success(
                        f"✅ {_ticker} removed · "
                        f"Realized P&L: {_ticker_realized_text} added to Total P&L"
                    )
                    st.rerun()

                updated_holdings.append({
                    "name": asset, "ticker": asset, "type": selected_type,
                    "qty": float(h["qty"]), "acb_usd": float(h["acb_usd"]),
                    "target_pct": tgt, "target_pct_2": tgt2,
                    "target_pct_3": tgt3, "fixed_pct": float(h.get("fixed_pct", 0))
                })

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Add New Asset")
    with st.sidebar.expander("+ Add", expanded=False):
        # Type first — determines which API to call
        type_options = ["crypto", "stock", "etf"]
        new_type = st.selectbox("Type", type_options, index=0, key="new_type")

        new_asset = st.text_input("Ticker (e.g. AAPL, BTC, PEPE)", key="new_as").strip().upper()

        # Re-fetch when ticker OR type changes
        prev_key = st.session_state.get("_new_as_prev", ("", ""))
        cur_key  = (new_asset, new_type)
        if new_asset != prev_key[0] or new_type != prev_key[1]:
            st.session_state["_new_as_prev"] = cur_key
            if new_asset:
                with st.spinner("Searching..."):
                    lp, src, cgid = fetch_single_price(new_asset, new_type)
                st.session_state["_new_lookup"] = (lp, src, cgid)
                if lp and lp > 0:
                    st.session_state["new_a"] = float(lp)
            else:
                st.session_state["_new_lookup"] = None
                st.session_state.pop("new_a", None)

        # Resolve lookup result
        lookup     = st.session_state.get("_new_lookup")
        live_price = 0.0
        cg_id      = None

        if new_asset and lookup is not None:
            lp, src, cgid = lookup
            if lp and lp > 0:
                live_price = lp
                cg_id      = cgid
                api_label  = "CoinGecko" if src == "coingecko" else "yfinance"
                st.success(f"✅ ${live_price:,.4f} · {api_label}")
            else:
                st.error("❌ Ticker not found")

        new_qty = st.number_input(
            "Quantity", min_value=0.0, key="new_qty", format="%.4f"
        )
        new_total_cost = st.number_input(
            "Total Cost (USD)", min_value=0.0, key="new_v", format="%.2f",
            help="Total money paid for this position"
        )
        if new_qty > 0 and new_total_cost > 0:
            new_acb = round(new_total_cost / new_qty, 8)
        else:
            new_acb = 0.0
        new_tgt  = st.number_input("Target % 1",  min_value=0.0, max_value=100.0, key="new_t",  format="%.1f")
        new_tgt2 = st.number_input("Target % 2",  min_value=0.0, max_value=100.0, key="new_t2", format="%.1f")
        new_tgt3 = st.number_input("Target % 3",  min_value=0.0, max_value=100.0, key="new_t3", format="%.1f")
        new_fixed = st.number_input("Fixed %",    min_value=0.0, max_value=100.0, key="new_f",  format="%.1f")
        new_date = st.date_input("Trade Date", value=datetime.now().date(), key="new_date")
        new_strategy = st.selectbox("Strategy",
                                    ["dca", "rebalance", "momentum", "fundamental", "other"],
                                    key="new_strategy")
        new_fund = st.radio("Funding Source", ["cash", "external"],
                            format_func=lambda v: "From CASH" if v == "cash" else "External Funds",
                            horizontal=True, key="new_fund")

        if st.button("Add Asset"):
            if not new_asset:
                st.error("Enter a ticker.")
            elif _is_duplicate_submit(f"_addasset_guard_{new_asset}"):
                st.warning("⏳ Already processing that — give it a moment before clicking again.")
            elif not live_price:
                st.error("❌ Ticker not found — cannot add.")
            elif new_qty <= 0 or new_total_cost <= 0:
                st.error("Enter a Quantity and Total Cost greater than 0.")
            else:
                # Load fresh data to avoid overwriting unsaved changes to other holdings
                fresh = load_portfolio()
                _new_total = new_qty * new_acb
                _new_funding = new_fund

                # Validate CASH balance up front — never silently clamp
                if _new_funding == "cash":
                    _new_cash_bal = next(
                        (float(c["qty"]) for c in fresh["holdings"] if c["ticker"].upper() == "CASH"),
                        0.0,
                    )
                    if _new_total > _new_cash_bal:
                        _new_cash_bal_text = mask(f"${_new_cash_bal:,.2f}")
                        _new_total_text = mask(f"${_new_total:,.2f}")
                        st.error(
                            f"❌ Insufficient CASH: balance is {_new_cash_bal_text}, "
                            f"need {_new_total_text}. Choose \"External Funds\" if buying with other money."
                        )
                        st.stop()

                # Persist CoinGecko mapping so fetch_prices() works for new crypto.
                # Setting COINGECKO_MAP here only covers the CURRENT process —
                # it's rebuilt from scratch (just the static seed dict) on every
                # restart/redeploy. The "coingecko_id" field on the holding
                # itself is what actually survives: save_portfolio() writes it
                # to the GSheet's "coingecko_id" column, and _load_and_fix_local
                # / load_from_gsheet re-populate COINGECKO_MAP from it on load.
                # Without it, any newly-added coin NOT already in the static
                # seed dict would lose price-fetching after the next redeploy —
                # fetch_prices() would then misroute its ticker to yfinance.
                if cg_id:
                    COINGECKO_MAP[new_asset] = cg_id
                fresh["holdings"].append({
                    "name": new_asset, "ticker": new_asset, "type": new_type,
                    "qty": new_qty, "acb_usd": new_acb,
                    "target_pct": new_tgt, "target_pct_2": new_tgt2, "target_pct_3": new_tgt3,
                    "fixed_pct": new_fixed, "coingecko_id": cg_id or "",
                })

                # Deduct buy cost from CASH — only when funded from CASH
                if _new_funding == "cash":
                    for _ch in fresh["holdings"]:
                        if _ch["ticker"].upper() == "CASH":
                            _ch["qty"] = float(_ch["qty"]) - _new_total
                            break

                fresh.setdefault("trades", []).append(make_trade_record(
                    ticker=new_asset, action="BUY", qty=new_qty,
                    price_usd=new_acb, date=new_date, strategy=new_strategy,
                    funding=_new_funding,
                ))
                save_portfolio(fresh)
                st.session_state["portfolio_cache"] = fresh
                for k in ["new_as", "new_qty", "new_v", "new_t", "new_t2", "new_t3", "new_f",
                          "new_type", "new_date", "new_strategy", "new_fund",
                          "_new_as_prev", "_new_lookup"]:
                    st.session_state.pop(k, None)
                st.session_state["portfolio_dirty"] = True
                st.success(f"✅ {new_asset} added!")
                st.rerun()

    _updated_tickers = [h["ticker"].upper() for h in updated_holdings]
    if len(updated_holdings) != len(portfolio["holdings"]) or \
       len(set(_updated_tickers)) != len(_updated_tickers):
        st.error(
            "⚠️ Detected an anomaly in the holdings data "
            "(duplicate ticker or mismatched element count) — "
            "update cancelled to prevent data corruption."
        )
    else:
        portfolio["holdings"] = sort_holdings(prune_zero_holdings(updated_holdings))
    return portfolio


# ─── Universal ticker price lookup ──────────────────────────────────────────
def fetch_single_price(ticker: str, asset_type: str = "stock") -> tuple:
    """Returns (price, source, cg_id).
    Strict routing: stocks/ETFs → yfinance only; crypto → CoinGecko only.
    ETFs trade on real exchanges same as stocks (GLD, IBIT, SPY, ...) — they
    were previously falling through to the CoinGecko branch below since only
    "stock" was checked, which could silently match an unrelated coin (or a
    thinly-traded tokenized-stock wrapper) with a similar ticker/name instead
    of the real exchange price, and would even persist that wrong mapping
    into COINGECKO_MAP for every future price refresh.
    """
    t = ticker.strip().upper()
    if not t:
        return 0.0, "not_found", None

    if asset_type in ("stock", "etf"):
        try:
            p = float(yf.Ticker(t).fast_info.last_price)
            if p and p > 0:
                return p, "yfinance", None
        except Exception:
            pass
        return 0.0, "not_found", None

    # crypto — always CoinGecko, never yfinance
    # Step 1: known mapping
    known_id = COINGECKO_MAP.get(t)
    if known_id:
        try:
            resp = requests.get(
                f"https://api.coingecko.com/api/v3/simple/price?ids={known_id}&vs_currencies=usd",
                timeout=5,
                headers=COINGECKO_HEADERS,
            ).json()
            price = resp.get(known_id, {}).get("usd", 0)
            if price and price > 0:
                return float(price), "coingecko", known_id
        except Exception:
            pass

    # Step 2: search by symbol (prefer exact symbol match)
    try:
        coins = requests.get(
            f"https://api.coingecko.com/api/v3/search?query={t}", timeout=5,
            headers=COINGECKO_HEADERS,
        ).json().get("coins", [])
        match = next(
            (c for c in coins if c["symbol"].upper() == t),
            coins[0] if coins else None,
        )
        if match:
            cg_id = match["id"]
            resp = requests.get(
                f"https://api.coingecko.com/api/v3/simple/price?ids={cg_id}&vs_currencies=usd",
                timeout=5,
                headers=COINGECKO_HEADERS,
            ).json()
            price = resp.get(cg_id, {}).get("usd", 0)
            if price and price > 0:
                COINGECKO_MAP[t] = cg_id
                return float(price), "coingecko", cg_id
    except Exception:
        pass

    return 0.0, "not_found", None


# ─── Stock Fundamentals ───────────────────────────────────────────────────────
INDUSTRY_PE_FALLBACK = {
    "MSFT": 32, "NVDA": 45, "AAPL": 28, "TSLA": 60,
    "META": 25, "AMZN": 40, "GOOGL": 22, "GLD": 0,
    "AVGO": 35, "PLTR": 35, "SPCX": 40,
    "default": 25,
}
MAG8_TICKERS = ["AAPL", "META", "AMZN", "GOOGL", "TSLA", "AVGO", "MSFT", "NVDA", "PLTR", "SPCX"]

@st.cache_data(ttl=900)  # 15min — matches fetch_stock_fundamentals' own ttl;
# was 1h, shortened after a live incident: a redeploy via git push (which
# Streamlit Cloud often serves as a hot-reload, NOT a full container
# restart — confirmed via logs showing "Pulling code changes...Updated
# app!" with no "Starting up repository" in between) does NOT clear
# st.cache_data's in-memory store. A bad result cached during a transient
# yfinance block therefore kept getting served for the REST of that
# cache's TTL even across multiple subsequent redeploys with fix after
# fix, since none of them were actually clearing anything — only the
# in-app "↻ Refresh" button (which explicitly calls st.cache_data.clear())
# or a genuine full cold restart does. Shortening the TTL bounds how long
# a bad cached result can survive on its own even with no explicit clear.
# Finnhub's free tier (60 calls/min, no published daily cap) doesn't need
# the aggressive 24h caching Alpha Vantage's 25/day forced on us.
def _fetch_fundamentals_finnhub(ticker: str) -> dict:
    """Fallback fundamentals source, used ONLY when yfinance's own fetch for
    this ticker has already failed. Returns {} (never raises) if no key is
    configured, the ticker isn't found, or the call fails — callers treat
    that identically to "no fallback available" and keep the original
    yfinance error / last-known-good.

    Field names (peBasicExclExtraTTM, epsInclExtraItemsTTM, roeTTM, etc.)
    confirmed correct against a real response after deploy (Finnhub has no
    public demo/sandbox key to verify against beforehand, unlike CoinGecko/
    Alpha Vantage) — each still tries a couple of plausible variants as a
    defensive fallback chain, kept even after verification since it costs
    nothing and protects against Finnhub renaming a field later."""
    # Unconditional entry marker, before even the API-key check — see
    # fetch_stock_fundamentals' own entry marker for why. If this line is
    # missing from the logs while that one IS present, the caller isn't
    # reaching this function at all (e.g. yfinance unexpectedly succeeding,
    # or a code path bypassing the fallback) rather than anything failing
    # inside it.
    print(f"[Stock Fundamentals] _fetch_fundamentals_finnhub() called for "
          f"{ticker} (key present: {bool(_FINNHUB_API_KEY)})")
    if not _FINNHUB_API_KEY:
        return {}
    try:
        resp = requests.get(
            "https://finnhub.io/api/v1/stock/metric",
            params={"symbol": ticker, "metric": "all", "token": _FINNHUB_API_KEY},
            timeout=10,
        )
        data = resp.json()
    except Exception as e:
        # Previously silent — found via a live incident where the Finnhub
        # key WAS valid (confirmed via the UI's "Finnhub 🔑" indicator) but
        # not a single "[Stock Fundamentals]" line appeared anywhere in the
        # Streamlit Cloud logs across a whole fetch cycle. This bare
        # `except: return {}` was the reason: whatever failed here (network
        # timeout, connection error, non-JSON response body) left zero
        # trace. Logging it means the actual cause is visible next time
        # instead of another silent dead end.
        print(f"[Stock Fundamentals] Finnhub /stock/metric request failed for {ticker}: {e}")
        return {}
    metric = data.get("metric") if isinstance(data, dict) else None
    if not metric:
        print(f"[Stock Fundamentals] Finnhub fallback failed for {ticker}: {data}")
        return {}

    # Temporary, targeted diagnostic (not a full dump) — Fwd P/E, PEG, and
    # quarter-over-quarter revenue growth are still missing from this
    # fallback because their real Finnhub field names aren't confirmed yet
    # (no public test key to verify against beforehand). Logs only the keys
    # that plausibly match, once, so the exact names can be read from
    # Streamlit Cloud's logs and wired in for real instead of guessed.
    _candidates = {k: v for k, v in metric.items()
                   if any(term in k.lower() for term in ("forward", "peg", "quarter"))}
    print(f"[Stock Fundamentals] Finnhub Fwd-PE/PEG/quarterly candidates for {ticker}: {_candidates}")
    if "series" in data:
        _series_keys = (list(data["series"].keys()) if isinstance(data.get("series"), dict) else data.get("series"))
        print(f"[Stock Fundamentals] Finnhub 'series' top-level shape for {ticker}: {_series_keys}")

    def _num(*keys):
        for key in keys:
            v = metric.get(key)
            if v in (None, "", "None", "-"):
                continue
            try:
                return float(v)
            except (TypeError, ValueError):
                continue
        return None

    _mcap    = _num("marketCapitalization")  # Finnhub reports this in millions USD
    _margin  = _num("netProfitMarginTTM", "netProfitMarginAnnual")
    _roe     = _num("roeTTM", "roeRfy")
    _rev_gr  = _num("revenueGrowthTTMYoy", "revenueGrowthQuarterlyYoy")
    _de      = _num("totalDebt/totalEquityQuarterly", "totalDebt/totalEquityAnnual")
    # Unit mismatch caught after deploy (margin/ROE/growth were rendering as
    # e.g. 6366.0% instead of 63.7%): Finnhub reports margin/ROE/growth
    # metrics as whole percentage points (63.66 meaning 63.66%), but the
    # table's rendering code expects yfinance's convention for these same
    # fields — a 0-1 FRACTION that IT multiplies by 100 for display. Divide
    # here so both sources land in the same fraction convention. debtToEquity
    # runs the other way: yfinance's own field is already percentage-points
    # (its renderer does NOT re-multiply), but Finnhub's is a plain ratio
    # (0.15 meaning 15%), so that one needs ×100 instead to match.
    # 24h change: NOT in /stock/metric at all (it's a snapshot of ratios,
    # not live quote data) — Finnhub's /quote endpoint is the standard,
    # widely-documented source for this (c=current, pc=previous close),
    # stable across virtually every Finnhub client/example seen, unlike
    # the /stock/metric field names above which needed post-deploy
    # correction. One extra call, well within the 60/min free-tier budget.
    change_pct = None
    try:
        q = requests.get(
            "https://finnhub.io/api/v1/quote",
            params={"symbol": ticker, "token": _FINNHUB_API_KEY},
            timeout=10,
        ).json()
        if isinstance(q, dict) and q.get("c") and q.get("pc"):
            change_pct = (float(q["c"]) / float(q["pc"]) - 1) * 100
    except Exception as e:
        print(f"[Stock Fundamentals] Finnhub /quote request failed for {ticker}: {e}")

    # QoQ revenue growth: not a single ratio field anywhere in Finnhub's
    # free tier — same as yfinance's own approach (fetch_stock_fundamentals'
    # yfinance path pulls quarterly_financials and diffs the two latest
    # quarters itself), computed here from /stock/financials' quarterly
    # income statement rather than guessed as a single metric field.
    rev_qoq = None
    try:
        fin = requests.get(
            "https://finnhub.io/api/v1/stock/financials",
            params={"symbol": ticker, "statement": "ic", "freq": "quarterly", "token": _FINNHUB_API_KEY},
            timeout=10,
        ).json()
        reports = fin.get("financials") if isinstance(fin, dict) else None
        if reports and len(reports) >= 2:
            def _rev_from_report(r):
                for key in ("revenue", "totalRevenue", "netSales", "salesRevenueNet"):
                    if r.get(key) not in (None, ""):
                        try:
                            return float(r[key])
                        except (TypeError, ValueError):
                            continue
                return None
            r0, r1 = _rev_from_report(reports[0]), _rev_from_report(reports[1])
            if r0 is not None and r1 not in (None, 0):
                rev_qoq = (r0 - r1) / abs(r1) * 100
            else:
                print(f"[Stock Fundamentals] Finnhub quarterly income statement for {ticker} "
                      f"has no recognizable revenue field — sample keys: {sorted(reports[0].keys())}")
        else:
            # This branch was previously unreachable in practice: `reports`
            # being None/empty/too-short (e.g. the free tier not actually
            # including this endpoint, a renamed response key, or Finnhub
            # returning an error dict instead of {"financials": [...]})
            # left rev_qoq silently None with ZERO diagnostic output —
            # exactly the live symptom (QoQ missing for every ticker, no
            # error anywhere in the logs). Logging the raw response here
            # means the next occurrence actually shows the real cause
            # instead of another silent no-op.
            print(f"[Stock Fundamentals] Finnhub quarterly financials for {ticker} "
                  f"returned no usable 'financials' list: {str(fin)[:300]}")
    except Exception as e:
        print(f"[Stock Fundamentals] Finnhub quarterly financials request failed for {ticker}: {e}")

    return {
        "pe":          _num("peBasicExclExtraTTM", "peExclExtraTTM", "peTTM", "peNormalizedAnnual"),
        # Forward P/E, PEG, and analyst price-target ("Analyst Upside") all
        # depend on forward-looking analyst ESTIMATES data, not trailing
        # company financials — that's a materially different (and usually
        # separately paywalled) data product from almost every provider,
        # free-tier Finnhub included. Left unavailable here rather than
        # guessed at a field that's unlikely to exist on the free tier at
        # all, vs. the fields above which just needed the right name.
        "fwd_pe":      None,
        "industry_pe": INDUSTRY_PE_FALLBACK.get(ticker.upper()) or INDUSTRY_PE_FALLBACK["default"],
        "peg":         None,
        "eps":         _num("epsInclExtraItemsTTM", "epsExclExtraItemsTTM", "epsTTM"),
        "rev_growth":  _rev_gr / 100 if _rev_gr is not None else None,
        "rev_qoq":     rev_qoq,
        "margin":      _margin / 100 if _margin is not None else None,
        "roe":         _roe / 100 if _roe is not None else None,
        "de_ratio":    _de * 100 if _de is not None else None,
        "market_cap":  _mcap * 1e6 if _mcap is not None else None,
        "upside":      None,  # see fwd_pe/peg comment — needs analyst estimates data
        "change_pct":  change_pct,
    }


@st.cache_data(ttl=900)  # was 1h — see _fetch_fundamentals_finnhub's
# decorator comment for why this needed shortening (git-push redeploys
# often hot-reload without clearing this cache, so a bad result from a
# transient yfinance block could otherwise survive every subsequent fix
# attempt for up to an hour; only "↻ Refresh" or a true cold restart
# actually cleared it before).
def fetch_stock_fundamentals(tickers: tuple, cache_hour: str = "") -> dict:
    """Fetch key fundamental metrics for stock tickers via yfinance, with
    a Finnhub fallback per-ticker when yfinance itself fails. No per-cycle
    budget cap needed here (unlike the old Alpha Vantage integration) —
    Finnhub's free tier is 60 calls/min with no daily cap, comfortably
    covering every ticker in one cycle even if yfinance fails for all of
    them."""
    # Unconditional entry marker — a full cycle (reported live) produced
    # 20 yfinance "Invalid Crumb" 401s (matching all 10 tickers x 2 calls
    # each) but NOT ONE "[Stock Fundamentals]" line from anywhere inside
    # the Finnhub fallback, even after fixing every silent except-block
    # found in it. This print has nothing it can fail on, so if it's
    # STILL missing from the next log, the function body genuinely isn't
    # running this cycle (st.cache_data serving a hit, or something
    # upstream skipping the call) rather than something failing silently
    # inside it — narrows the search instead of guessing further.
    print(f"[Stock Fundamentals] fetch_stock_fundamentals() running for "
          f"{len(tickers)} tickers, cache_hour={cache_hour!r}")
    _ensure_yfinance_crumb_sane()
    result = {}

    for ticker in tickers:
        try:
            yf_obj = yf.Ticker(ticker)

            # Try fast_info first (more reliable, less rate-limited) — also
            # pulls market cap and the 24h change (last_price vs previous
            # close) from this same call, no extra round trip.
            market_cap = None
            change_pct = None
            try:
                fi = yf_obj.fast_info
                current_price  = float(fi.last_price or 0)
                _prev_close    = float(fi.previous_close or 0)
                _mcap          = fi.market_cap
                if _mcap:
                    market_cap = float(_mcap)
                if current_price > 0 and _prev_close > 0:
                    change_pct = (current_price / _prev_close - 1) * 100
            except Exception as e:
                current_price = 0
                if _is_yfinance_crumb_error(e):
                    _reset_yfinance_auth()

            # Get .info with error capture
            try:
                info = yf_obj.info
            except Exception as e:
                if _is_yfinance_crumb_error(e):
                    _reset_yfinance_auth()
                _fh = _fetch_fundamentals_finnhub(ticker)
                if _fh:
                    _fh["_source"] = "finnhub"
                    result[ticker] = _fh
                else:
                    result[ticker] = {"_error": str(e)[:100]}
                continue

            if not info or len(info) < 5:
                _fh = _fetch_fundamentals_finnhub(ticker)
                if _fh:
                    _fh["_source"] = "finnhub"
                    result[ticker] = _fh
                else:
                    result[ticker] = {"_error": "empty info dict"}
                continue

            # Fall back to .info only for whichever piece fast_info couldn't provide
            if market_cap is None:
                _mcap_info = info.get("marketCap")
                if _mcap_info:
                    try:
                        market_cap = float(_mcap_info)
                    except (TypeError, ValueError):
                        market_cap = None
            if change_pct is None:
                _prev_close_info = info.get("regularMarketPreviousClose") or info.get("previousClose")
                _cur_price_info  = info.get("currentPrice") or info.get("regularMarketPrice")
                if _cur_price_info and _prev_close_info:
                    try:
                        change_pct = (float(_cur_price_info) / float(_prev_close_info) - 1) * 100
                    except (TypeError, ValueError, ZeroDivisionError):
                        change_pct = None

            current_price = (info.get("currentPrice")
                             or info.get("regularMarketPrice")
                             or current_price
                             or 0)
            target_price  = info.get("targetMeanPrice") or 0
            upside = ((target_price - current_price) / current_price * 100
                      ) if current_price > 0 and target_price > 0 else None

            trailing_pe = info.get("trailingPE")
            industry_pe = (info.get("industryPe") or info.get("industryTrailingPE")
                           or INDUSTRY_PE_FALLBACK.get(ticker.upper())
                           or INDUSTRY_PE_FALLBACK["default"])

            # QoQ revenue growth from quarterly financials. Found via a
            # real ticker (AMZN): Yahoo's most-recent-quarter column can be
            # NaN — not missing/absent, an actual NaN value sitting in
            # position 0 (confirmed live: AMZN's 2026-06-30 column was NaN
            # while every older column had a real number) — presumably a
            # reporting-lag placeholder Yahoo hasn't backfilled yet. Blindly
            # comparing iloc[0] vs iloc[1] silently produced NaN (not an
            # exception, so this wasn't being caught before), which
            # _safe_num() correctly later converts to None — meaning the
            # QoQ badge simply vanishes with no error anywhere. Dropping
            # NaNs first and comparing the two most recent REAL values
            # makes this robust against Yahoo's occasional not-yet-
            # populated latest quarter for any ticker, not just AMZN.
            qoq = None
            try:
                qf       = yf_obj.quarterly_financials
                revenues = qf.loc["Total Revenue"].dropna()
                if len(revenues) >= 2:
                    qoq = (revenues.iloc[0] - revenues.iloc[1]) / abs(revenues.iloc[1]) * 100
            except Exception:
                pass

            # PEG
            peg = info.get("pegRatio") or info.get("trailingPegRatio")
            if peg is None and trailing_pe is not None and trailing_pe > 0:
                eg = info.get("earningsGrowth") or info.get("earningsQuarterlyGrowth")
                if eg and eg > 0:
                    calc = round(trailing_pe / (eg * 100), 2)
                    peg = calc if 0.1 <= calc <= 10 else None

            result[ticker] = {
                "_source":     "yfinance",
                "pe":          trailing_pe,
                "fwd_pe":      info.get("forwardPE"),
                "industry_pe": industry_pe,
                "peg":         peg,
                "eps":         info.get("trailingEps"),
                "rev_growth":  info.get("revenueGrowth"),
                "rev_qoq":     qoq,
                "margin":      info.get("profitMargins"),
                "de_ratio":    info.get("debtToEquity"),
                "roe":         info.get("returnOnEquity"),
                "upside":      upside,
                "market_cap":  market_cap,
                "change_pct":  change_pct,
            }
        except Exception as e:
            if _is_yfinance_crumb_error(e):
                _reset_yfinance_auth()
            _fh = _fetch_fundamentals_finnhub(ticker)
            if _fh:
                _fh["_source"] = "finnhub"
                result[ticker] = _fh
            else:
                result[ticker] = {"_error": str(e)[:100]}

    # Same bug class the Crypto Health Monitor hit (see fetch_crypto_global's
    # docstring): st.cache_data only skips caching when the wrapped function
    # RAISES — it doesn't know "every ticker got _error" is a failure, so a
    # single bad yfinance stretch would otherwise get cached as "the
    # answer" for the full 1h ttl, holding the WHOLE table blank for up to
    # an hour even if yfinance recovers seconds later. Raise instead so the
    # next rerun gets a fresh attempt, and main() falls back to
    # _LAST_GOOD_FUNDAMENTALS in the meantime. A PARTIAL result (some
    # tickers succeeded) is still returned/cached normally.
    if tickers and all("_error" in v for v in result.values()):
        raise RuntimeError("yfinance: every ticker in this batch failed")

    # NOTE: deliberately NOT also raising when every ticker's result came
    # from the Finnhub fallback (all `_source == "finnhub"`) — tried that
    # and it was a real regression, not an improvement. Raising discards
    # this function's return value entirely; main()'s except-handler
    # replaces it with `{"_error": ...}` for every ticker, and if this
    # happens on a fresh process (e.g. right after the redeploy this same
    # change shipped in) _LAST_GOOD_FUNDAMENTALS is still empty — so instead
    # of a partially-filled table (Finnhub's P/E, EPS, margins, etc. all
    # present, just missing Fwd P/E/PEG/Upside), the user saw EVERY column
    # blank. A degraded-but-present Finnhub result is strictly better than
    # discarding it for nothing, so it's cached normally like any other
    # partial result — only a TOTAL failure (every ticker _error, the
    # check above) is worth raising for.
    return result


def _fmt(val, fmt="", suffix="", na="—"):
    if val is None or (isinstance(val, float) and val != val):
        return na
    try:
        return f"{val:{fmt}}{suffix}"
    except Exception:
        return na


def _safe_num(val):
    """Coerce to a real, finite float — None, NaN, +/-inf, and unparseable
    values (e.g. an empty string) are all treated as "no data". Fixes
    silently-leaked NaN (e.g. a 0-revenue prior quarter making QoQ growth
    divide out to NaN) reaching an f-string as the literal text "nan", and
    keeps NaN from slipping past an `is not None` check into a color
    threshold comparison."""
    if val is None or val == "":
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float("inf"), float("-inf")):  # NaN / inf
        return None
    return f


def _badge(text, bg, fg="#000000"):
    return (f'<span style="background:{bg}; color:{fg}; padding:2px 5px; '
            f'border-radius:3px; font-weight:600; white-space:nowrap;">{text}</span>')


def _rated_cell(value, text, low_good=True, thresholds=None):
    """Return html for a light-theme colored badge. Green/yellow/red pastel."""
    NA = '<span style="color:#bbbbbb;">—</span>'
    if value is None:
        return NA, None
    if thresholds is None:
        thresholds = (0.5, 1.5)
    lo, hi = thresholds
    if low_good:
        if value <= lo:   bg, fg = "#d4f5ee", "#007a5e"
        elif value <= hi: bg, fg = "#fff8cc", "#8a6d00"
        else:             bg, fg = "#ffe0d4", "#cc3300"
    else:
        if value >= hi:   bg, fg = "#d4f5ee", "#007a5e"
        elif value >= lo: bg, fg = "#fff8cc", "#8a6d00"
        else:             bg, fg = "#ffe0d4", "#cc3300"
    return _badge(text, bg, fg), bg


def _pe_like_cell(value, fmt=".1f", thresholds=(20, 35)):
    """Cell for a P/E-style ratio (P/E, Fwd P/E, PEG). A negative value
    means the underlying earnings/growth figure is negative, so the ratio
    itself is not meaningful — it must never be color-rated as a low,
    attractive multiple. Rendered as a neutral dash with an explanatory
    tooltip instead of feeding it into the green/yellow/red thresholds."""
    NA = '<span style="color:#bbbbbb;">—</span>'
    if value is None:
        return NA
    if value < 0:
        return (
            '<span style="color:#999999; font-style:italic;" '
            'title="Negative — not currently profitable, ratio is not meaningful">'
            '— (N/P)</span>'
        )
    return _rated_cell(value, _fmt(value, fmt), low_good=True, thresholds=thresholds)[0]


def generate_fundamentals_table(fund: dict, holding_tickers: set = None, mag8_tickers: list = None) -> str:
    holding_tickers = holding_tickers or set()
    mag8_tickers    = mag8_tickers or []
    headers = [
        ("Asset",          ""),
        ("Market Cap",     "Valuation · 24h"),
        ("P/E",            "Price / Earnings"),
        ("Fwd P/E",        "Next year est."),
        ("vs Industry",    "Sector avg"),
        ("PEG",            "P/E / Growth"),
        ("EPS",            "Earnings per share"),
        ("Rev Growth",     "Revenue YoY + QoQ"),
        ("Net Margin",     "Profit / Revenue"),
        ("Debt/Eq",        "Leverage ratio"),
        ("ROE",            "Return on equity"),
        ("Analyst Upside", "Analyst price target"),
    ]

    CB  = "padding:8px 10px; border:1px solid #e0e0e0; min-width:100px; font-size:12px;"
    th_r = f'style="{CB} text-align:right; background:#f5f5f5; color:#1a1a1a; font-weight:600; white-space:nowrap;"'
    th_l = f'style="{CB} text-align:left;  background:#f5f5f5; color:#1a1a1a; font-weight:600;"'
    sb_r = f'style="{CB} text-align:right; background:#fafafa; color:#888888; font-style:italic; font-size:10px;"'
    sb_l = f'style="{CB} text-align:left;  background:#fafafa; color:#888888; font-style:italic; font-size:10px;"'

    html = ('<div style="overflow-x:auto; margin-top:8px; background:#ffffff; padding:4px;">'
            '<table style="border-collapse:collapse; font-family:\'IBM Plex Mono\',monospace;'
            ' font-size:12px; width:100%; background:#ffffff;">\n<thead>\n<tr>\n')
    for i, (col, _) in enumerate(headers):
        html += f'  <th {th_l if i == 0 else th_r}>{col}</th>\n'
    html += '</tr>\n<tr>\n'
    for i, (_, sub) in enumerate(headers):
        html += f'  <td {sb_l if i == 0 else sb_r}>{sub}</td>\n'
    html += '</tr>\n</thead>\n<tbody>\n'

    NA_SPAN = '<span style="color:#bbbbbb;">—</span>'

    # One continuous table: held tickers first, then the rest of the fixed
    # MAG8_TICKERS benchmark set — each group sorted by market cap
    # descending, with missing-market-cap tickers pushed to the bottom of
    # their group instead of being dropped (never filtered out entirely).
    def _mcap_sort_key(item):
        _, d = item
        mc = _safe_num((d or {}).get("market_cap"))
        return (0 if mc is not None else 1, -(mc or 0))

    held_rows      = [(t, d) for t, d in fund.items() if t.upper() in holding_tickers]
    remaining_rows = [(t, d) for t, d in fund.items() if t.upper() not in holding_tickers]
    held_rows.sort(key=_mcap_sort_key)
    remaining_rows.sort(key=_mcap_sort_key)
    all_rows = held_rows + remaining_rows

    idx = 0
    for ticker, d in all_rows:
        is_holding = ticker.upper() in holding_tickers
        is_mag8    = ticker.upper() in mag8_tickers
        row_bg  = "#fafafa" if is_mag8 and not is_holding else ("#ffffff" if idx % 2 == 0 else "#f9f9f9")
        td_base = f"{CB} background:{row_bg}; color:#1a1a1a;"
        td_r    = f'style="{td_base} text-align:right;"'
        td_wide = f'style="{td_base} text-align:left; min-width:220px;"'

        if is_holding:
            asset_label = (f'<span style="color:#f7931a;">★</span>'
                           f'<span style="font-weight:600;"> {ticker}</span>')
        else:
            asset_label = ticker
        td_l = f'style="{td_base} text-align:left; font-weight:{"600" if is_holding else "400"};"'
        idx += 1

        # _safe_num() coerces None/NaN/inf/empty all to None, so a silently
        # NaN-valued field (e.g. QoQ from a zero prior-quarter revenue) can
        # never reach an f-string as the literal text "nan" or slip past an
        # `is not None` check into a color-threshold comparison.
        pe          = _safe_num(d.get("pe"))
        fwd_pe      = _safe_num(d.get("fwd_pe"))
        industry_pe = _safe_num(d.get("industry_pe"))
        peg         = _safe_num(d.get("peg"))
        eps         = _safe_num(d.get("eps"))
        rev         = _safe_num(d.get("rev_growth"))
        qoq         = _safe_num(d.get("rev_qoq"))
        margin      = _safe_num(d.get("margin"))
        de          = _safe_num(d.get("de_ratio"))
        roe         = _safe_num(d.get("roe"))
        upside      = _safe_num(d.get("upside"))
        mcap        = _safe_num(d.get("market_cap"))
        chg         = _safe_num(d.get("change_pct"))

        # Two-line cell, same structure/badge styling as Rev Growth below:
        # line 1 = market cap (neutral), line 2 = 24h change (green/red).
        if mcap is None:
            mcap_html = NA_SPAN
        else:
            mcap_str = f"${mcap/1e12:.2f}T" if mcap >= 1e12 else f"${mcap/1e9:.1f}B"
            mcap_parts = [f'<span style="color:#1a1a1a;">{mcap_str}</span>']
            if chg is None:
                mcap_parts.append(NA_SPAN)
            else:
                s      = "+" if chg >= 0 else ""
                arrow  = "↑" if chg >= 0 else "↓"
                bg, fg = ("#d4f5ee", "#007a5e") if chg >= 0 else ("#ffe0d4", "#cc3300")
                mcap_parts.append(_badge(f"{arrow} {s}{chg:.2f}%", bg, fg))
            mcap_html = '<br>'.join(mcap_parts)

        # P/E-style ratios: a negative value (from negative earnings/growth)
        # is never color-rated as a bargain — see _pe_like_cell().
        pe_html    = _pe_like_cell(pe,     ".1f", thresholds=(20, 35))
        fwdpe_html = _pe_like_cell(fwd_pe, ".1f", thresholds=(20, 35))

        if industry_pe == 0:
            vsind_html = '<span style="color:#888888; font-style:italic;">N/A — ETF</span>'
        elif pe is not None and pe > 0 and industry_pe:
            ratio = pe / industry_pe
            if ratio < 0.8:   label, bg, fg = "UNDERVALUED ↓", "#d4f5ee", "#007a5e"
            elif ratio < 1.2: label, bg, fg = "FAIR ~",        "#fff8cc", "#8a6d00"
            else:             label, bg, fg = "EXPENSIVE ↑",   "#ffe0d4", "#cc3300"
            vsind_html = _badge(f"P/E {pe:.1f} vs {industry_pe} · {label}", bg, fg)
        else:
            vsind_html = NA_SPAN

        peg_html = _pe_like_cell(peg, ".2f", thresholds=(1, 2))
        eps_html = _rated_cell(eps, f"${eps:.2f}", low_good=False, thresholds=(0, 3))[0] if eps is not None else NA_SPAN

        parts = []
        if rev is not None:
            s = "+" if rev > 0 else ""
            yoy_pct = rev * 100
            if yoy_pct > 10:   bg, fg = "#d4f5ee", "#007a5e"
            elif yoy_pct >= 0: bg, fg = "#fff8cc", "#8a6d00"
            else:              bg, fg = "#ffe0d4", "#cc3300"
            parts.append(_badge(f"YoY {s}{yoy_pct:.1f}%", bg, fg))
        if qoq is not None:
            s = "+" if qoq > 0 else ""
            if qoq > 10:   bg, fg = "#d4f5ee", "#007a5e"
            elif qoq >= 0: bg, fg = "#fff8cc", "#8a6d00"
            else:          bg, fg = "#ffe0d4", "#cc3300"
            parts.append(_badge(f"QoQ {s}{qoq:.1f}%", bg, fg))
        rev_html = '<br>'.join(parts) if parts else NA_SPAN

        margin_html = _rated_cell(margin, f"{margin*100:.1f}%", low_good=False, thresholds=(0.10, 0.20))[0] if margin is not None else NA_SPAN
        # Bug found during a full formula audit: de (yfinance's debtToEquity)
        # is already in percentage-point form (NVDA=16.97 meaning a D/E
        # ratio of 0.1697, verified live) — same convention as its own
        # display (_fmt shows "16.97" raw, no further scaling) — but the
        # threshold was still (0.5, 1.5), a FRACTION-scale pair. Every real
        # D/E value (typically 10-100+) blew past 1.5, so this always
        # rendered red regardless of whether leverage was actually low or
        # high. Thresholds rescaled ×100 to match: D/E ratio <=0.5 (i.e.
        # <=50 in this convention) is conservative/green, <=1.5 (<=150) is
        # moderate/yellow, above that is red.
        de_html     = _rated_cell(de,     _fmt(de, ".2f"),        low_good=True,  thresholds=(50, 150))[0]  if de     is not None else NA_SPAN
        roe_html    = _rated_cell(roe,    f"{roe*100:.1f}%",      low_good=False, thresholds=(0.05, 0.15))[0] if roe    is not None else NA_SPAN

        if upside is not None:
            arrow = "↑" if upside >= 0 else "↓"
            s     = "+" if upside >= 0 else ""
            up_html = _rated_cell(upside, f"{s}{upside:.1f}% {arrow}", low_good=False, thresholds=(0, 10))[0]
        else:
            up_html = NA_SPAN

        html += (f'<tr>'
                 f'<td {td_l}>{asset_label}</td>'
                 f'<td {td_r}>{mcap_html}</td>'
                 f'<td {td_r}>{pe_html}</td>'
                 f'<td {td_r}>{fwdpe_html}</td>'
                 f'<td {td_wide}>{vsind_html}</td>'
                 f'<td {td_r}>{peg_html}</td>'
                 f'<td {td_r}>{eps_html}</td>'
                 f'<td {td_r}>{rev_html}</td>'
                 f'<td {td_r}>{margin_html}</td>'
                 f'<td {td_r}>{de_html}</td>'
                 f'<td {td_r}>{roe_html}</td>'
                 f'<td {td_r}>{up_html}</td>'
                 f'</tr>\n')

    html += ('</tbody>\n</table>\n</div>\n'
             '<div style="margin-top:10px; font-size:11px; color:#888888;'
             ' font-family:\'IBM Plex Mono\',monospace;">'
             'Legend: '
             '<span style="background:#d4f5ee;color:#007a5e;padding:1px 5px;border-radius:2px;font-weight:600;">■ Good</span>&nbsp; '
             '<span style="background:#fff8cc;color:#8a6d00;padding:1px 5px;border-radius:2px;font-weight:600;">■ Fair</span>&nbsp; '
             '<span style="background:#ffe0d4;color:#cc3300;padding:1px 5px;border-radius:2px;font-weight:600;">■ Watch</span>&nbsp; '
             '<span style="color:#bbbbbb;">— No data</span>'
             '</div>')
    return html


# ─── Crypto Health Monitor ────────────────────────────────────────────────────
# Holdings → underlying crypto mapping
HEALTH_MONITOR_MAP = {
    # flow_scale: reference daily ETF-flow magnitude in USD millions, used to
    # scale the netflow thresholds/formatting per asset instead of one
    # BTC-sized absolute number for everyone (BTC flows run ~100M/day,
    # LINK flows run ~1M/day — a fixed 100M threshold would never trigger
    # for LINK).
    "IBIT": {"display": "BTC",  "coingecko_id": "bitcoin",   "binance_symbol": "BTCUSDT",  "flow_scale": 100},
    "ETHA": {"display": "ETH",  "coingecko_id": "ethereum",  "binance_symbol": "ETHUSDT",  "flow_scale": 50},
    "SOL":  {"display": "SOL",  "coingecko_id": "solana",    "binance_symbol": "SOLUSDT",  "flow_scale": 10},
    "LINK": {"display": "LINK", "coingecko_id": "chainlink", "binance_symbol": "LINKUSDT", "flow_scale": 1},
    # flow_scale=5 (pivot 2.5M) calibrated against Farside's real /hyp/
    # data: ~3.9M average daily flow, ~108M max — sized between SOL (10)
    # and LINK's placeholder (1, never actually exercised since Farside
    # doesn't cover LINK at all).
    "HYPE": {"display": "HYPE", "coingecko_id": "hyperliquid", "binance_symbol": "HYPEUSDT", "flow_scale": 5},
    # ONDO/WLD/ENA have no spot ETF (fetch_etf_netflow's `pages` dict has no
    # entry for them, so ETF Netflow renders as "—" for these rows) — kept
    # simple rather than guessing a flow_scale that's never exercised.
    "ONDO": {"display": "ONDO", "coingecko_id": "ondo-finance",   "binance_symbol": "ONDOUSDT", "flow_scale": 1},
    "WLD":  {"display": "WLD",  "coingecko_id": "worldcoin-wld",  "binance_symbol": "WLDUSDT",  "flow_scale": 1},
    "ENA":  {"display": "ENA",  "coingecko_id": "ethena",         "binance_symbol": "ENAUSDT",  "flow_scale": 1},
}

# Coins to show in the Crypto Health Monitor purely to WATCH — no portfolio
# position required or implied. Deliberately a hardcoded constant, not a
# portfolio.json field or UI control: on Streamlit Cloud this app syncs
# portfolio.json's holdings/trades from Google Sheets (see load_from_gsheet)
# using a FIXED schema of named worksheets — any extra top-level key added
# to the local JSON (like a "watchlist" list) would just get silently
# dropped on the next GSheet reload, since that function only ever
# reconstructs {holdings, trades, usd_cad_rate, realized_pnl_total}. A
# real persisted watchlist would need its own GSheet worksheet wired into
# that sync path — more than this "just let me see HYPE too" ask needs.
# Edit this list directly to add/remove a watch-only coin.
CRYPTO_WATCHLIST = ["HYPE"]

# "Last known good" fallback for the Crypto Health Monitor's flakier fetches
# (CoinGecko /global, per-coin ATH, and the whole per-asset health table —
# funding rate, OI change, long/short, ETF netflow, 30d vol). MODULE-LEVEL
# globals, not st.session_state: the page's 60s auto-refresh is a real
# <meta http-equiv="refresh"> full browser reload, not a soft Streamlit
# rerun — that starts a brand-new session every time, so session_state
# would never actually carry a value across refreshes. A module-level dict
# lives in the running server process instead, so it survives across every
# session/reload for as long as the app process stays up.
#
# NOTE: deliberately NOT also persisted to a local file. Checked first —
# Streamlit Community Cloud wipes the app's local filesystem on every
# redeploy/reboot (confirmed via Streamlit's own community forum:
# https://discuss.streamlit.io/t/files-lost-after-reboot-in-streamlit-cloud/33917
# and https://discuss.streamlit.io/t/can-streamlit-community-cloud-recover-a-lost-local-sqlite-file-after-a-reboot-redeploy/121770),
# same as the in-memory dict — so a local cache file would add complexity
# and a new failure mode for zero actual benefit on this host. Surviving
# an actual redeploy would need an external store (this app's existing
# Google Sheet sync is the natural candidate) — a bigger, separate change,
# not worth doing speculatively.
#
# Never written to portfolio.json/the Google Sheet, and never influences
# any calculation — purely a display fallback for when a fetch comes back
# empty (e.g. hit a rate limit / ran out of API quota this cycle).
_LAST_GOOD_CRYPTO_GLOBAL = {}
_LAST_GOOD_ATH = {}
_LAST_GOOD_COIN_DATA = {}  # {ticker: {field: value}}
# Same pattern, same reasoning, for Stock Fundamentals — a ticker yfinance
# fails to fetch this cycle keeps showing its last real numbers instead of
# a blank row.
_LAST_GOOD_FUNDAMENTALS = {}  # {ticker: {field: value}}


@st.cache_data(ttl=300)
def fetch_fear_greed() -> dict:
    """Fear & Greed index — independent source (alternative.me, not
    CoinGecko), split out from fetch_crypto_global so a CoinGecko outage
    doesn't also blank this out. Raises on failure so it isn't cached (see
    fetch_crypto_global's docstring for why that matters)."""
    fng = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10).json()
    entry = fng["data"][0]
    return {"fng_value": int(entry["value"]), "fng_label": entry["value_classification"]}


@st.cache_data(ttl=300)
def fetch_crypto_global() -> dict:
    """CoinGecko /global + BTC/ETH market data (dominance, total mcap,
    total mcap ex-BTC/ETH).

    IMPORTANT: raises on total failure instead of returning an all-None
    dict. st.cache_data only caches a function's return value, never an
    exception — so if this returned {} (or all-None fields) on failure,
    THAT WOULD GET CACHED for the full 300s ttl, meaning a single 429
    guarantees N/A for the next 5 minutes even if CoinGecko recovers 10s
    later (with the page's 60s auto-refresh, that's up to 5 refresh cycles
    stuck on stale N/A). Raising means main() gets a fresh attempt on the
    very next call instead, and falls back to _LAST_GOOD_CRYPTO_GLOBAL
    there in the meantime.
    """
    last_err = "unknown error"
    # Retry up to 2 times. Timeout kept generous (15s — this endpoint is
    # genuinely a bit slow) rather than cut short, since a too-tight
    # timeout was killing responses that would have succeeded given a
    # couple more seconds (that's what caused an earlier N/A regression).
    for attempt in range(2):
        try:
            _resp = requests.get(
                "https://api.coingecko.com/api/v3/global",
                timeout=15,
                headers=COINGECKO_HEADERS,
            )
            if _resp.status_code != 200:
                # A JSONDecodeError alone doesn't say WHY the body wasn't
                # JSON (blocked by a WAF? rate-limited? something else?) —
                # the status code + a snippet of the actual body is what's
                # needed to tell those apart.
                last_err = f"HTTP {_resp.status_code}: {_resp.text[:150]!r}"
                time.sleep(2)
                continue
            g = _resp.json()["data"]
            result = {}
            result["btc_dom"]     = g["market_cap_percentage"].get("btc")
            result["mcap_change"] = g.get("market_cap_change_percentage_24h_usd")
            _total_usd = g.get("total_market_cap", {}).get("usd") or 0
            result["total_mcap"] = _total_usd
            try:
                _markets = requests.get(
                    "https://api.coingecko.com/api/v3/coins/markets"
                    "?vs_currency=usd&ids=bitcoin,ethereum&order=market_cap_desc&per_page=2&page=1",
                    timeout=8,
                    headers=COINGECKO_HEADERS,
                ).json()
                _btc_mcap = next((c["market_cap"] for c in _markets if c["id"] == "bitcoin"), 0) or 0
                _eth_mcap = next((c["market_cap"] for c in _markets if c["id"] == "ethereum"), 0) or 0
                result["total_2"] = _total_usd - _btc_mcap - _eth_mcap if _total_usd > 0 else None
                # 24h change for total_2
                _btc_chg = next((c.get("price_change_percentage_24h", 0) or 0
                                 for c in _markets if c["id"] == "bitcoin"), 0)
                _eth_chg = next((c.get("price_change_percentage_24h", 0) or 0
                                 for c in _markets if c["id"] == "ethereum"), 0)
                _btc_w = _btc_mcap / (_btc_mcap + _eth_mcap) if (_btc_mcap + _eth_mcap) > 0 else 0.5
                _btc_eth_chg = _btc_chg * _btc_w + _eth_chg * (1 - _btc_w)
                _total_chg = result.get("mcap_change") or 0
                result["total_2_change"] = (_total_chg - _btc_eth_chg * (_btc_mcap + _eth_mcap) / _total_usd) \
                                           if _total_usd > 0 else None
            except Exception:
                _mcap_pct = g.get("market_cap_percentage", {})
                _btc_pct  = (_mcap_pct.get("btc") or 0) / 100
                _eth_pct  = (_mcap_pct.get("eth") or 0) / 100
                result["total_2"] = _total_usd * (1 - _btc_pct - _eth_pct) if _total_usd > 0 else None
            return result
        except Exception as _e:
            # Captured so the UI can show the REAL failure reason (status
            # code / exception) instead of a bare "N/A".
            last_err = f"{type(_e).__name__}: {_e}"
            time.sleep(2)
    raise RuntimeError(last_err)


@st.cache_data(ttl=300)
def _fetch_binance(symbol: str, _cbust: str = "") -> dict:
    """
    Try multiple free public APIs for derivatives data.
    Falls back gracefully if all fail.
    """
    d = {}
    coin = symbol.replace("USDT", "")

    # --- Funding Rate: Bitget (no geo-restriction) ---
    try:
        url = f"https://api.bitget.com/api/v2/mix/market/current-fund-rate?symbol={coin}USDT&productType=usdt-futures"
        r = requests.get(url, timeout=8)
        data = r.json()
        if data.get("code") == "00000" and data.get("data"):
            fr = float(data["data"][0].get("fundingRate", 0)) * 100
            d["funding_rate"] = fr
    except Exception:
        pass

    # --- Funding Rate fallback: OKX ---
    if "funding_rate" not in d:
        try:
            inst_id = f"{coin}-USDT-SWAP"
            url = f"https://www.okx.com/api/v5/public/funding-rate?instId={inst_id}"
            r = requests.get(url, timeout=8)
            data = r.json()
            if data.get("code") == "0" and data.get("data"):
                fr = float(data["data"][0].get("fundingRate", 0)) * 100
                d["funding_rate"] = fr
        except Exception:
            pass

    # --- OI Change: OKX ---
    try:
        url = f"https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-volume?ccy={coin}&period=1D&limit=2"
        r = requests.get(url, timeout=8)
        data = r.json()
        if data.get("code") == "0" and data.get("data"):
            items = data["data"]
            if len(items) >= 2:
                oi_now  = float(items[0][1])
                oi_prev = float(items[1][1])
                if oi_prev > 0:
                    d["oi_change"] = (oi_now - oi_prev) / oi_prev * 100
    except Exception:
        pass

    # --- Long/Short Ratio ---
    if "ls_ratio" not in d:
        # Primary: Binance (works for all coins)
        try:
            url = (f"https://fapi.binance.com/futures/data/globalLongShortAccountRatio"
                   f"?symbol={symbol}&period=1h&limit=1")
            r = requests.get(url, timeout=8)
            if r.status_code == 200:
                items = r.json()
                if items and isinstance(items, list):
                    long_ratio  = float(items[0].get("longAccount", 0))
                    short_ratio = float(items[0].get("shortAccount", 0))
                    if short_ratio > 0:
                        d["ls_ratio"]   = round(long_ratio / short_ratio, 3)
                        d["long_pct"]   = round(long_ratio * 100, 1)
                        d["short_pct"]  = round(short_ratio * 100, 1)
        except Exception:
            pass

    # Fallback: OKX (handles fraction format for BTC/ETH and ratio format for LINK/SOL)
    if "ls_ratio" not in d:
        try:
            url = (f"https://www.okx.com/api/v5/rubik/stat/contracts/"
                   f"long-short-account-ratio?ccy={coin}&period=1H&limit=1")
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                data = r.json()
                if data.get("code") == "0" and data.get("data"):
                    item = data["data"][0]  # [timestamp, value]
                    raw_val = float(item[1])
                    # OKX returns two formats:
                    # - BTC/ETH: fraction 0-1 (e.g. 0.85 = 85% long)
                    # - LINK/SOL: direct ratio (e.g. 2.11 = longs/shorts)
                    if raw_val <= 1.0:
                        long_ratio  = raw_val
                        short_ratio = 1.0 - long_ratio
                        if short_ratio > 0:
                            d["ls_ratio"]  = round(long_ratio / short_ratio, 3)
                            d["long_pct"]  = round(long_ratio * 100, 1)
                            d["short_pct"] = round(short_ratio * 100, 1)
                    else:
                        d["ls_ratio"]  = round(raw_val, 3)
                        long_pct       = round(raw_val / (1 + raw_val) * 100, 1)
                        d["long_pct"]  = long_pct
                        d["short_pct"] = round(100 - long_pct, 1)
        except Exception:
            pass

    return d


@st.cache_data(ttl=1800)
def fetch_all_ath() -> dict:
    """Fetch ATH change % + a few other /coins/markets fields (ATH date,
    market cap rank, circulating/max supply) for all monitored coins via
    CoinGecko. Returns {cg_id: {"ath_pct", "ath_date", "rank",
    "circ_supply", "max_supply"} or None}."""
    result = {}

    # Attempt 1: batch call (fastest) — every field below comes from this
    # SAME response already being fetched for ath_pct, so the rank/supply/
    # ath_date additions cost zero extra requests on the common path.
    try:
        all_ids = ",".join(e["coingecko_id"] for e in HEALTH_MONITOR_MAP.values())
        resp = requests.get(
            "https://api.coingecko.com/api/v3/coins/markets",
            params={
                "vs_currency": "usd",
                "ids": all_ids,
                "per_page": 10,
                "sparkline": "false",
            },
            headers=COINGECKO_HEADERS,
            timeout=15,
        )
        if resp.status_code == 200:
            for coin in resp.json():
                val = coin.get("ath_change_percentage")
                if val is not None:
                    result[coin["id"]] = {
                        "ath_pct":     val,
                        "ath_date":    coin.get("ath_date"),
                        "rank":        coin.get("market_cap_rank"),
                        "circ_supply": coin.get("circulating_supply"),
                        "max_supply":  coin.get("max_supply"),
                        "vol_24h":     coin.get("total_volume"),
                    }
            # Check if all coins returned
            all_ids_list = [e["coingecko_id"] for e in HEALTH_MONITOR_MAP.values()]
            if all(result.get(cg_id) is not None for cg_id in all_ids_list):
                return result
        # On 429 (or any other non-200), fall straight through to the
        # per-coin fallback below — no point sleeping here first, that was
        # 10s taken straight out of the fallback loop's own time budget.
    except Exception:
        pass

    # Attempt 2: per-coin, single try each (was up to 2 tries + a between-
    # coin sleep — that ate the 35s shared budget after only 2 of the 4
    # coins, which is why BTC/ETH came through but SOL/LINK stayed "—").
    # One generously-timed-out (15s) attempt per coin, no retry, no extra
    # sleep: a failed/rate-limited coin just falls through to None and the
    # loop moves on immediately, so the budget stretches across all 4
    # instead of being spent on retrying the first ones that struggle.
    # Budget scales with how many coins are monitored — was a flat 45s
    # tuned for ~4-5 coins; with 8+ now, that same flat budget would starve
    # whichever coins land at the end of the loop on any batch failure.
    _ath_deadline = time.monotonic() + max(45, 7 * len(HEALTH_MONITOR_MAP))
    all_entries = list(HEALTH_MONITOR_MAP.values())
    # Coins with no last-known-good ATH value yet (brand new to the map)
    # go FIRST: an established coin that gets cut off by the deadline still
    # has _LAST_GOOD_ATH to fall back on (see main()), but a coin that's
    # never been fetched successfully has nothing — being last in a shared,
    # bounded budget silently meant "always blank on any bad day" for it.
    all_entries.sort(key=lambda e: e["coingecko_id"] in _LAST_GOOD_ATH)
    for entry in all_entries:
        cg_id = entry["coingecko_id"]
        if result.get(cg_id) is not None:
            continue  # already have from batch
        if time.monotonic() > _ath_deadline:
            break  # out of time budget — leave this and remaining coins as None below

        try:
            resp = requests.get(
                f"https://api.coingecko.com/api/v3/coins/{cg_id}",
                params={
                    "localization": "false",
                    "tickers": "false",
                    "market_data": "true",
                    "community_data": "false",
                    "developer_data": "false",
                },
                headers=COINGECKO_HEADERS,
                timeout=15,
            )
            if resp.status_code == 200:
                md = resp.json().get("market_data", {})
                ath_val = md.get("ath_change_percentage", {})
                ath_val = ath_val.get("usd") if isinstance(ath_val, dict) else ath_val
                ath_date = md.get("ath_date", {})
                ath_date = ath_date.get("usd") if isinstance(ath_date, dict) else ath_date
                vol_24h = md.get("total_volume", {})
                vol_24h = vol_24h.get("usd") if isinstance(vol_24h, dict) else vol_24h
                if ath_val is not None:
                    result[cg_id] = {
                        "ath_pct":     ath_val,
                        "ath_date":    ath_date,
                        "rank":        md.get("market_cap_rank"),
                        "circ_supply": md.get("circulating_supply"),
                        "max_supply":  md.get("max_supply"),
                        "vol_24h":     vol_24h,
                    }
        except Exception:
            pass

        # A batch-call 429 usually means we're already at the edge of the
        # rate limit — firing the per-coin fallbacks back-to-back with zero
        # gap tends to burn through whatever's left in one burst (this is
        # why only the first coin or two would come back while the rest
        # stayed None). A small gap between requests costs little against
        # the 45s budget above and lets some of that limit recover.
        time.sleep(0.5)

    for entry in all_entries:
        result.setdefault(entry["coingecko_id"], None)

    # If literally every coin came back empty — batch AND every per-coin
    # fallback — this is a sustained CoinGecko block, not one flaky coin.
    # Raise instead of returning an all-None dict: st.cache_data would
    # otherwise cache that emptiness for the full 30-minute ttl, so the
    # next rerun would just replay the same failure instead of retrying.
    # A PARTIAL result (some coins None) is still returned/cached normally
    # — those are real successes worth keeping.
    if not any(v is not None for v in result.values()):
        raise RuntimeError("CoinGecko ATH: batch + all per-coin fallbacks returned nothing")

    return result


@st.cache_data(ttl=3600)
def fetch_etf_netflow() -> dict:
    """
    Scrape daily ETF netflow from Farside Investors (plain HTML, no bot protection).
    Returns dict: {cg_id: {"value": netflow_float_millions_or_None, "date": str_or_None}}
    `date` is Farside's own label for the row the value came from (e.g. "11 Apr"),
    so the UI can show which day's flow is actually being displayed — this used to
    silently show a PRIOR day's number with no indication it wasn't today's.
    """
    import re

    pages = {
        "bitcoin":     "https://farside.co.uk/bitcoin-etf-flow-all-data/",
        "ethereum":    "https://farside.co.uk/ethereum-etf-flow-all-data/",
        "solana":      "https://farside.co.uk/sol/",
        "hyperliquid": "https://farside.co.uk/hyp/",  # verified live — title
        # "Hyperliquid ETF Flow (US$m) – Farside Investors", same table
        # shape as /sol/ (Minimum/Maximum/Average/Total summary rows above
        # the dated rows, already handled by the is_date filter below).
    }
    # LINK DOES have real US spot ETFs now (Grayscale's converted trust,
    # Dec 2025; Bitwise's CLNK on NYSE Arca, Jan 2026) — checked live, this
    # isn't "no ETF exists" the way it used to be. Farside just hasn't
    # added a tracking page for it yet (checked their nav + guessed common
    # URL patterns — /link/, /chainlink/, /clnk/ — all 404 as of writing).
    # Revisit if/when they add one.
    result = {"chainlink": {"value": None, "date": None}}
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }
    for cg_id, url in pages.items():
        try:
            resp = requests.get(url, headers=headers, timeout=12)

            if resp.status_code != 200:
                result[cg_id] = {"value": None, "date": None}
                continue

            html = resp.text

            # Parse rows to find the most recent DATE row
            # (skip any row where first cell is not a valid date)
            import re as _re

            rows = _re.findall(r'<tr[^>]*>(.*?)</tr>', html, _re.DOTALL | _re.IGNORECASE)

            last_total = None
            last_date = None
            for row in reversed(rows):
                cells = _re.findall(r'<td[^>]*>(.*?)</td>', row, _re.DOTALL | _re.IGNORECASE)
                if len(cells) < 3:
                    continue
                # Clean HTML tags
                cleaned = [_re.sub(r'<[^>]+>', '', c).strip() for c in cells]

                # First cell must look like a date
                row_date = cleaned[0]
                is_date = bool(
                    _re.match(r'\d{1,2}\s+\w+', row_date) or       # "11 Apr"
                    _re.match(r'\d{1,2}/\d{1,2}/\d{2,4}', row_date) or  # "11/04/2026"
                    _re.match(r'\d{4}-\d{2}-\d{2}', row_date)      # "2026-04-11"
                )
                if not is_date:
                    continue

                # Last cell = Total column. Only a genuinely MISSING cell
                # ('-'/'—'/empty) means "not published yet" — a literal
                # "0"/"0.0" is a real zero-flow day and must NOT be treated
                # the same way, or a real $0 today gets silently replaced
                # by an OLDER day's nonzero number with no indication the
                # figure shown isn't actually today's.
                total_raw = cleaned[-1]
                if not total_raw or total_raw in ('-', '—', ''):
                    continue
                total_raw = total_raw.replace(',', '').replace(' ', '')
                if total_raw.startswith('(') and total_raw.endswith(')'):
                    total_raw = '-' + total_raw[1:-1]
                try:
                    val = float(total_raw)
                except ValueError:
                    continue
                last_total = val
                last_date = row_date
                break

            result[cg_id] = {"value": last_total, "date": last_date}  # value in USD millions

        except Exception:
            result[cg_id] = {"value": None, "date": None}

        time.sleep(0.8)

    return result


@st.cache_data(ttl=3600)
def fetch_all_30d_vols() -> dict:
    """Compute 30d annualised volatility via yfinance using log returns."""
    TICKER_MAP = {
        # Crypto (native)
        "SOL":   "SOL-USD",
        "LINK":  "LINK-USD",
        "ENA":   "ENA-USD",
        "WLD":   "WLD-USD",
        "ONDO":  "ONDO-USD",
        "ROSE":  "ROSE-USD",
        # PENGU removed — confirmed via live Streamlit Cloud logs that
        # Yahoo has no "PENGU-USD" ticker at all ("No data found, symbol
        # may be delisted"), same as HYPE-USD before it. Not currently
        # held either, so this was unconditionally retrying and failing
        # every hour (this function loops its whole TICKER_MAP regardless
        # of current holdings) for a ticker nothing needs right now, purely
        # generating log noise. If PENGU becomes a holding again, it'll
        # need the same CoinGecko-fallback treatment HYPE already has —
        # which requires adding it to HEALTH_MONITOR_MAP too, not just
        # here (see fetch_all_30d_vols' CoinGecko fallback pass below).
        # ETFs (underlying crypto proxy)
        "BTC":   "BTC-USD",    # proxy for IBIT
        "ETH":   "ETH-USD",    # proxy for ETHA
        # Stocks & ETFs (direct ticker)
        "MSFT":  "MSFT",
        "NVDA":  "NVDA",
        "GLD":   "GLD",
    }
    results = {}
    for symbol, yf_ticker in TICKER_MAP.items():
        # Small gap between the 12 back-to-back yfinance calls — this
        # function is cached for an hour so it runs rarely, but hammering
        # yfinance with zero delay risks it starting to rate-limit/empty-
        # respond partway through the loop.
        time.sleep(0.3)
        try:
            data = yf.download(yf_ticker, period="60d", interval="1d",
                               progress=False, auto_adjust=True)
            if data.empty:
                results[symbol] = None
                continue
            close = data["Close"].squeeze().dropna().tail(30)
            if len(close) < 20:
                results[symbol] = None
                continue
            log_returns = np.log(close / close.shift(1)).dropna()
            results[symbol] = round(float(log_returns.std() * np.sqrt(365) * 100), 1)
        except Exception:
            results[symbol] = None

    # CoinGecko fallback for coins Yahoo Finance simply doesn't carry at
    # all (verified directly — e.g. "HYPE-USD" returns "No data found,
    # symbol may be delisted" from yfinance, it was never listed there in
    # the first place). Only runs for symbols still None above, using the
    # SAME log-return/annualisation formula so the numbers stay comparable
    # across both sources.
    for symbol, entry in HEALTH_MONITOR_MAP.items():
        display = entry["display"]
        if results.get(display) is not None:
            continue  # yfinance already got it
        cg_id = entry.get("coingecko_id")
        if not cg_id:
            continue
        try:
            resp = requests.get(
                f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart",
                params={"vs_currency": "usd", "days": "30", "interval": "daily"},
                headers=COINGECKO_HEADERS,
                timeout=15,
            )
            if resp.status_code != 200:
                continue
            prices = [p[1] for p in resp.json().get("prices", [])]
            if len(prices) < 20:
                continue
            close = pd.Series(prices)
            log_returns = np.log(close / close.shift(1)).dropna()
            results[display] = round(float(log_returns.std() * np.sqrt(365) * 100), 1)
        except Exception:
            pass

    return results


@st.cache_data(ttl=300)
def fetch_crypto_health(holdings_tickers: tuple, ath_data: str, vol_data: str) -> dict:
    """
    holdings_tickers: tuple of portfolio tickers.
    ath_data / vol_data: JSON-serialised dicts (hashable for cache).
    """
    ath = json.loads(ath_data)
    vol = json.loads(vol_data)
    result = {}
    for holding_ticker in holdings_tickers:
        entry = HEALTH_MONITOR_MAP.get(holding_ticker.upper())
        if not entry:
            continue
        d = {"display": entry["display"]}
        d.update(_fetch_binance(entry["binance_symbol"], _cbust=datetime.now().strftime("%Y-%m-%d-%H")))
        _ath_entry = ath.get(entry["coingecko_id"]) or {}
        d["ath_change"]  = _ath_entry.get("ath_pct")
        d["ath_date"]    = _ath_entry.get("ath_date")
        d["mcap_rank"]   = _ath_entry.get("rank")
        d["circ_supply"] = _ath_entry.get("circ_supply")
        d["max_supply"]  = _ath_entry.get("max_supply")
        d["vol_24h"]     = _ath_entry.get("vol_24h")
        d["vol_30d"]     = vol.get(entry["display"])
        result[holding_ticker] = d
    return result


def _health_badge(text, bg, fg):
    return (f'<span style="background:{bg};color:{fg};padding:2px 6px;'
            f'border-radius:3px;font-weight:600;white-space:nowrap;">{text}</span>')


def generate_crypto_health_table(coin_data: dict, fng_val=None, btc_dom=None, prev_data: dict = None,
                                  watchlist_tickers: tuple = ()) -> str:
    """prev_data: {ticker: {field: value}} snapshot from the PREVIOUS fetch
    cycle (see prev_coin_data in main()) — used only to draw ↑/↓ trend
    arrows on Funding Rate/OI Change; never affects any calculation.
    watchlist_tickers: tickers shown with no actual portfolio position
    (see CRYPTO_WATCHLIST) — marked with a 👁 so they're never mistaken
    for a real holding."""
    prev_data = prev_data or {}
    NA = '<span style="color:#bbbbbb;">—</span>'
    # Grouped so related metrics sit together and read as one narrative:
    # size/liquidity -> price position/risk -> derivatives sentiment ->
    # institutional flow -> verdict (was a flatter, less deliberate order).
    headers = [
        ("Asset",        ""),
        ("Rank / Supply", "Mcap rank · % circulating"),
        ("24h Volume",   "Total USD traded"),
        ("From ATH",     "vs All-Time High"),
        ("30d Vol",      "Annualised vol"),
        ("vs BTC",       "30d vol · relative risk"),
        ("Funding Rate", "Perp rate/8h"),
        ("Long/Short",   "ratio · >1 long · <1 short"),
        ("ETF Netflow",  "Daily USD flow (M)"),
        ("Action",       "Recommendation"),
    ]

    # BTC's own 30d vol — the benchmark every other row's "vs BTC" column is
    # measured against, same idea as Stock Health's "vs Industry" P/E column.
    _btc_vol = None
    for _t, _d in coin_data.items():
        if _d.get("display") == "BTC":
            _btc_vol = _d.get("vol_30d")
            break

    def _trend_arrow(current, previous, epsilon):
        """Neutral-grey ↑/↓ vs the previous fetch cycle — direction only,
        no bullish/bearish judgement (the level-based badge color already
        carries that). Empty string when there's nothing to compare yet."""
        if current is None or previous is None:
            return ""
        diff = current - previous
        if diff > epsilon:
            return ' <span style="color:#999999;font-size:9px;" title="up from last update">↑</span>'
        if diff < -epsilon:
            return ' <span style="color:#999999;font-size:9px;" title="down from last update">↓</span>'
        return ""
    CB   = "padding:9px 12px; border:1px solid #e0e0e0; min-width:110px; font-size:12px;"
    th_r = f'style="{CB} text-align:right; background:#f5f5f5; color:#1a1a1a; font-weight:600; white-space:nowrap;"'
    th_l = f'style="{CB} text-align:left;  background:#f5f5f5; color:#1a1a1a; font-weight:600;"'
    sb_r = f'style="{CB} text-align:right; background:#fafafa; color:#888888; font-style:italic; font-size:10px;"'
    sb_l = f'style="{CB} text-align:left;  background:#fafafa; color:#888888; font-style:italic; font-size:10px;"'

    html = ('<div style="overflow-x:auto;margin-top:8px;background:#ffffff;padding:4px;">'
            '<table style="border-collapse:collapse;font-family:\'IBM Plex Mono\',monospace;'
            'font-size:12px;width:100%;background:#ffffff;">\n<thead>\n<tr>\n')
    for i, (col, _) in enumerate(headers):
        html += f'  <th {th_l if i == 0 else th_r}>{col}</th>\n'
    html += '</tr>\n<tr>\n'
    for i, (_, sub) in enumerate(headers):
        html += f'  <td {sb_l if i == 0 else sb_r}>{sub}</td>\n'
    html += '</tr>\n</thead>\n<tbody>\n'

    # Ordered by market cap (rank #1 = biggest, first) rather than
    # HEALTH_MONITOR_MAP's fixed dict order — keeps the table correctly
    # sorted as new coins are added or ranks shift, instead of needing a
    # manual reorder each time. A coin whose rank fetch failed sorts last.
    sorted_coin_data = sorted(
        coin_data.items(),
        key=lambda kv: kv[1].get("mcap_rank") or float("inf"),
    )

    for idx, (holding_ticker, d) in enumerate(sorted_coin_data):
        row_bg  = "#ffffff" if idx % 2 == 0 else "#f9f9f9"
        td_base = f"{CB} background:{row_bg}; color:#1a1a1a;"
        td_r    = f'style="{td_base} text-align:right;"'
        td_l    = f'style="{td_base} text-align:left; font-weight:600;"'

        display    = d.get("display", holding_ticker)
        fr         = d.get("funding_rate")
        oi_chg     = d.get("oi_change")
        vol_24h    = d.get("vol_24h")
        etf_flow   = d.get("etf_netflow")
        etf_date   = d.get("etf_netflow_date")
        ath        = d.get("ath_change")
        ath_date   = d.get("ath_date")
        mcap_rank  = d.get("mcap_rank")
        circ_supply = d.get("circ_supply")
        max_supply  = d.get("max_supply")
        vol        = d.get("vol_30d")
        # Reference daily flow magnitude for this asset (BTC=100 default),
        # used to scale the ETF-netflow thresholds and decimal precision
        # below instead of one BTC-sized absolute number for every asset.
        flow_scale = HEALTH_MONITOR_MAP.get(holding_ticker.upper(), {}).get("flow_scale", 100)
        flow_decimals = 2 if flow_scale < 10 else 1

        if fr is None and oi_chg is None:
            label = f'{display} <span title="Derivatives data unavailable in this region" style="cursor:help;">⚠️</span>'
        else:
            label = display
        if holding_ticker in watchlist_tickers:
            label += ' <span title="On your watchlist — not an actual holding" style="cursor:help;color:#888888;">👁</span>'

        _prev = prev_data.get(holding_ticker, {})

        # Funding rate
        if fr is not None:
            if fr > 0.01:             ffg, fbg = "#cc3300", "#ffe0d4"  # very high — warning red
            elif fr > 0.005:          ffg, fbg = "#8a6d00", "#fff8cc"  # elevated — yellow
            elif fr >= -0.002:        ffg, fbg = "#007a5e", "#d4f5ee"  # neutral — green
            elif fr >= -0.008:        ffg, fbg = "#2255cc", "#e8f0ff"  # slightly negative — blue
            else:                     ffg, fbg = "#1a5276", "#aed6f1"  # very negative — dark blue
            fr_html = _health_badge(f"{fr:+.4f}%", fbg, ffg) + _trend_arrow(fr, _prev.get("funding_rate"), 0.0005)
        else:
            fr_html = NA

        # 24h Volume — informational (like CoinGecko's own volume column),
        # not a directional signal the way OI change was, so one neutral
        # badge instead of red/green thresholds.
        if vol_24h is not None:
            if vol_24h >= 1e9:      vol24_str = f"${vol_24h/1e9:.2f}B"
            elif vol_24h >= 1e6:    vol24_str = f"${vol_24h/1e6:.1f}M"
            elif vol_24h >= 1e3:    vol24_str = f"${vol_24h/1e3:.1f}K"
            else:                   vol24_str = f"${vol_24h:.0f}"
            vol24_html = _health_badge(vol24_str, "#f0f0f0", "#333333")
        else:
            vol24_html = NA

        # Long/Short ratio
        ls        = d.get("ls_ratio")
        long_pct  = d.get("long_pct")
        if ls is not None:
            if long_pct is None:
                long_pct  = round(ls / (1 + ls) * 100, 1)
            if ls >= 1.0:
                lbg, lfg = "#d4f5ee", "#007a5e"   # longs dominant — green
            else:
                lbg, lfg = "#ffe0d4", "#cc3300"   # shorts dominant — red
            ls_html = _health_badge(f"{ls:.2f}", lbg, lfg)
        else:
            ls_html = NA

        # ETF Netflow — thresholds scaled to this asset's typical daily flow
        # size (originally a flat 50M pivot calibrated for BTC's ~100M scale;
        # 0.5x scale reproduces that exactly for BTC and scales down for
        # smaller-flow assets like LINK).
        if etf_flow is not None:
            _flow_pivot = 0.5 * flow_scale
            if etf_flow > _flow_pivot:     efg, ebg = "#007a5e", "#d4f5ee"
            elif etf_flow > 0:             efg, ebg = "#007a5e", "#e8f9f4"
            elif etf_flow > -_flow_pivot:  efg, ebg = "#8a6d00", "#fff8cc"
            else:                          efg, ebg = "#cc3300", "#ffe0d4"
            sign = "+" if etf_flow >= 0 else ""
            etf_html = _health_badge(f"{sign}{etf_flow:.{flow_decimals}f}M", ebg, efg)
            # Farside's own row date, so it's clear whether this is truly
            # today's flow or the last day they'd actually published (a
            # $0 today used to be silently swapped for an older nonzero
            # day with nothing on screen indicating that had happened).
            if etf_date:
                etf_html += f'<div style="font-size:9px;color:#999999;margin-top:2px;">as of {etf_date}</div>'
        else:
            etf_html = NA

        # From ATH — plus how long ago that ATH was, so a -40% doesn't read
        # the same whether it's a fresh pullback or a multi-year drawdown.
        if ath is not None:
            if ath > -30:   abg, afg = "#d4f5ee", "#007a5e"
            elif ath > -60: abg, afg = "#fff8cc", "#8a6d00"
            else:           abg, afg = "#ffe0d4", "#cc3300"
            ath_html = _health_badge(f"{ath:.1f}%", abg, afg)
            if ath_date:
                try:
                    _days_since_ath = (datetime.now(timezone.utc) - datetime.fromisoformat(
                        ath_date.replace("Z", "+00:00"))).days
                    ath_html += f'<div style="font-size:9px;color:#999999;margin-top:2px;">{_days_since_ath}d ago</div>'
                except Exception:
                    pass
        else:
            ath_html = NA

        # Market cap rank + % of max supply already circulating — a coin
        # closer to its max supply has less future dilution risk than one
        # with a lot of unlocked/unminted supply still ahead of it. Some
        # coins (ETH, SOL) have no max supply at all — genuinely uncapped/
        # inflationary, not missing data, so labelled as such instead of
        # left blank. LINK, by contrast, IS capped (1B max) — verified via
        # a live API check rather than assumed.
        if mcap_rank is not None:
            rank_str = f"#{mcap_rank}"
            if max_supply and circ_supply is not None:
                pct_circ = circ_supply / max_supply * 100
                if pct_circ >= 90:   spg, sbg2 = "#007a5e", "#d4f5ee"
                elif pct_circ >= 70: spg, sbg2 = "#8a6d00", "#fff8cc"
                else:                spg, sbg2 = "#cc3300", "#ffe0d4"
                supply_html = _health_badge(f"{rank_str} · {pct_circ:.0f}% circ.", sbg2, spg)
            else:
                supply_html = _health_badge(f"{rank_str} · no max supply", "#f0f0f0", "#666666")
        else:
            supply_html = NA

        # 30d volatility
        if vol is not None:
            if vol < 50:   vbg, vfg = "#d4f5ee", "#007a5e"
            elif vol < 80: vbg, vfg = "#fff8cc", "#8a6d00"
            else:          vbg, vfg = "#ffe0d4", "#cc3300"
            vol_html = _health_badge(f"{vol:.0f}%", vbg, vfg) + _trend_arrow(vol, _prev.get("vol_30d"), 1.0)
        else:
            vol_html = NA

        # vs BTC — same idea as Stock Health's "vs Industry" P/E column:
        # relative context instead of a bare absolute number. BTC's own row
        # reads as the 1.0x baseline rather than comparing to itself.
        if display == "BTC":
            vsbtc_html = _health_badge("1.0x · Baseline", "#f0f0f0", "#666666")
        elif vol is not None and _btc_vol:
            ratio = vol / _btc_vol
            if ratio < 0.85:   rbg, rfg, rlabel = "#d4f5ee", "#007a5e", "Calmer"
            elif ratio <= 1.3: rbg, rfg, rlabel = "#fff8cc", "#8a6d00", "≈ Same"
            else:              rbg, rfg, rlabel = "#ffe0d4", "#cc3300", "Riskier"
            vsbtc_html = _health_badge(f"{ratio:.1f}x · {rlabel}", rbg, rfg)
        else:
            vsbtc_html = NA

        # ── Action Recommendation (balanced short + mid term) ──
        ls = d.get("ls_ratio")

        score = 0
        # (weight, text) so the reason line can show the STRONGEST drivers
        # first instead of whichever signal happened to be checked first —
        # a score of +2 (e.g. "deep value") is a bigger deal than a +1
        # ("alt season conditions") and should lead.
        reasons_bull = []
        reasons_bear = []

        # --- Macro context ---
        if fng_val is not None:
            if fng_val <= 20:
                score += 2; reasons_bull.append((2, "extreme fear = opportunity"))
            elif fng_val <= 35:
                score += 1; reasons_bull.append((1, "fear zone"))
            elif fng_val >= 80:
                score -= 2; reasons_bear.append((2, "extreme greed"))
            elif fng_val >= 65:
                score -= 1; reasons_bear.append((1, "greed zone"))

        if btc_dom is not None:
            if btc_dom > 60:
                score -= 1; reasons_bear.append((1, "BTC dominance very high"))
            elif btc_dom < 45:
                score += 1; reasons_bull.append((1, "alt season conditions"))

        # --- Mid-term: ATH drawdown ---
        if ath is not None:
            if ath < -70:
                score += 2; reasons_bull.append((2, f"deep value {ath:.0f}% from ATH"))
            elif ath < -50:
                score += 1; reasons_bull.append((1, f"{ath:.0f}% from ATH"))
            elif ath > -15:
                score -= 1; reasons_bear.append((1, "near ATH — limited upside"))

        # --- Mid-term: ETF Netflow ---
        # Strong/mild thresholds as multiples of flow_scale (100M / 20M were
        # the original BTC-only numbers; BTC's scale of 100 reproduces them
        # exactly, so this is a pure generalization, not a new calibration).
        if etf_flow is not None:
            _flow_strong = 1.0 * flow_scale
            _flow_mild   = 0.2 * flow_scale
            if etf_flow > _flow_strong:
                score += 2; reasons_bull.append((2, f"strong ETF inflow +{etf_flow:.{flow_decimals}f}M"))
            elif etf_flow > _flow_mild:
                score += 1; reasons_bull.append((1, "ETF inflows positive"))
            elif etf_flow < -_flow_strong:
                score -= 2; reasons_bear.append((2, f"heavy ETF outflow {etf_flow:.{flow_decimals}f}M"))
            elif etf_flow < -_flow_mild:
                score -= 1; reasons_bear.append((1, "ETF outflows"))

        # --- Short-term: Funding rate ---
        if fr is not None:
            if fr > 0.015:
                score -= 2; reasons_bear.append((2, f"very high funding {fr:+.4f}%"))
            elif fr > 0.008:
                score -= 1; reasons_bear.append((1, f"elevated funding {fr:+.4f}%"))
            elif fr < -0.005:
                score += 2; reasons_bull.append((2, "shorts paying — contrarian buy"))
            elif fr < -0.002:
                score += 1; reasons_bull.append((1, "negative funding"))

        # --- Short-term: OI Change ---
        if oi_chg is not None:
            if oi_chg > 8:
                score += 1; reasons_bull.append((1, f"OI rising +{oi_chg:.1f}%"))
            elif oi_chg < -8:
                score -= 1; reasons_bear.append((1, f"OI dropping {oi_chg:.1f}%"))

        # --- Short-term: Long/Short ratio ---
        if ls is not None:
            if ls > 3.0:
                score -= 2; reasons_bear.append((2, f"extremely crowded longs {ls:.2f}"))
            elif ls > 2.0:
                score -= 1; reasons_bear.append((1, f"crowded longs {ls:.2f}"))
            elif ls < 0.6:
                score += 2; reasons_bull.append((2, f"shorts dominant {ls:.2f}"))
            elif ls < 0.8:
                score += 1; reasons_bull.append((1, f"short-heavy {ls:.2f}"))

        # --- Volatility penalty ---
        if vol is not None and vol > 100:
            score -= 1; reasons_bear.append((1, f"extreme vol {vol:.0f}%"))

        # Strongest-first within each direction.
        reasons_bull.sort(key=lambda r: -r[0])
        reasons_bear.sort(key=lambda r: -r[0])
        _bull_texts = [t for _, t in reasons_bull]
        _bear_texts = [t for _, t in reasons_bear]

        # ── Map score to action — reason line now shows up to the top 2
        # drivers (was just the first signal found, which dropped every
        # other contributing factor even when several agreed) joined by
        # " · ". The balanced HOLD case shows one factor from EACH side
        # instead of the content-free "balanced signals" placeholder, so
        # it's clear what's actually pulling in both directions.
        if score >= 3:
            action = "ACCUMULATE"
            bg, fg = "#d4f5ee", "#007a5e"
            reason = " · ".join(_bull_texts[:2]) if _bull_texts else "multiple bullish signals"
        elif score >= 1:
            action = "HOLD +"
            bg, fg = "#e8f4ff", "#1a6bbf"
            reason = " · ".join(_bull_texts[:2]) if _bull_texts else "conditions stable"
        elif score >= -1:
            action = "HOLD"
            bg, fg = "#e8f0ff", "#2255cc"
            if _bull_texts and _bear_texts:
                reason = f"bull: {_bull_texts[0]} · bear: {_bear_texts[0]}"
            elif _bull_texts or _bear_texts:
                reason = " · ".join((_bull_texts + _bear_texts)[:2])
            else:
                reason = "no strong signals either way"
        elif score >= -3:
            action = "WATCH"
            bg, fg = "#fff8cc", "#8a6d00"
            reason = " · ".join(_bear_texts[:2]) if _bear_texts else "caution advised"
        else:
            action = "REDUCE"
            bg, fg = "#ffe0d4", "#cc3300"
            reason = " · ".join(_bear_texts[:2]) if _bear_texts else "multiple bearish signals"

        sig_html = (
            f'<span style="background:{bg};color:{fg};padding:3px 10px;'
            f'border-radius:4px;font-weight:700;font-size:11px;'
            f'white-space:nowrap;">{action}</span>'
            f'<div style="font-size:10px;color:#888888;margin-top:4px;'
            f'max-width:170px;line-height:1.3;">{reason}</div>'
        )

        html += (f'<tr>'
                 f'<td {td_l}>{label}</td>'
                 f'<td {td_r}>{supply_html}</td>'
                 f'<td {td_r}>{vol24_html}</td>'
                 f'<td {td_r}>{ath_html}</td>'
                 f'<td {td_r}>{vol_html}</td>'
                 f'<td {td_r}>{vsbtc_html}</td>'
                 f'<td {td_r}>{fr_html}</td>'
                 f'<td {td_r}>{ls_html}</td>'
                 f'<td {td_r}>{etf_html}</td>'
                 f'<td {td_r}>{sig_html}</td>'
                 f'</tr>\n')

    html += ('</tbody>\n</table>\n</div>\n'
             '<div style="margin-top:10px;font-size:11px;color:#888888;'
             'font-family:\'IBM Plex Mono\',monospace;">'
             'Action guide: '
             '<span style="background:#d4f5ee;color:#007a5e;padding:1px 5px;border-radius:2px;font-weight:600;">ACCUMULATE</span>&nbsp;'
             '<span style="background:#e8f0ff;color:#2255cc;padding:1px 5px;border-radius:2px;font-weight:600;">HOLD</span>&nbsp;'
             '<span style="background:#fff8cc;color:#8a6d00;padding:1px 5px;border-radius:2px;font-weight:600;">WATCH</span>&nbsp;'
             '<span style="background:#ffe0d4;color:#cc3300;padding:1px 5px;border-radius:2px;font-weight:600;">REDUCE</span>'
             '</div>')
    return html


# ─── Main App ─────────────────────────────────────────────────────────────────
def main():
    st.session_state.setdefault("privacy_mode", False)
    if st.session_state.get("portfolio_dirty"):
        st.session_state["portfolio_dirty"] = False
    if st.session_state.get("_force_reload"):
        st.session_state["_force_reload"] = False
        st.session_state.pop("portfolio_cache", None)
        st.cache_data.clear()
    # Always force-load from GSheet on first run of new session
    if "portfolio_cache" not in st.session_state:
        st.session_state["_gsheet_reload"] = True
    portfolio = load_portfolio()
    portfolio["holdings"] = prune_zero_holdings(portfolio["holdings"])
    portfolio["holdings"] = sort_holdings(portfolio["holdings"])

    # ── Auto-adjust for stock splits ──
    # Runs on every load; only actually does anything (and only persists)
    # when a NEW split is found since the last check (see
    # apply_stock_splits' docstring for why it never retroactively replays
    # a ticker's whole split history). Visible st.info() instead of a
    # silent background fix, so a redeploy/number change is never a
    # surprise.
    portfolio, _split_messages = apply_stock_splits(portfolio)
    if _split_messages:
        save_portfolio(portfolio)
        st.session_state["portfolio_cache"] = portfolio
        for _msg in _split_messages:
            st.info(_msg)

    # ── Trade delete via query param (link inside the Trade Journal table) ──
    # st.button can't live inside a custom HTML table, so the delete
    # control there is a plain <a href="?del_trade=ID"> — a real browser
    # navigation (not a JS bridge) reloading the top-level app with the id
    # in the URL. Handled here, as early in the script as possible, before
    # anything else renders.
    _del_trade_id = st.query_params.get("del_trade")
    if _del_trade_id:
        fresh = load_portfolio()
        _deleted = next((x for x in fresh.get("trades", []) if x["id"] == _del_trade_id), None)
        if _deleted is not None:
            fresh["trades"] = [x for x in fresh["trades"] if x["id"] != _del_trade_id]
            _del_ticker  = str(_deleted.get("ticker", "")).upper()
            _del_qty     = float(_deleted.get("qty") or 0)
            _del_price   = float(_deleted.get("price_usd") or 0)
            _del_action  = _deleted.get("action")
            _del_funding = _deleted.get("funding") or "cash"

            if _del_ticker == "CASH":
                # A deposit/withdrawal record — reverse directly (CASH's
                # acb_usd is always 1.0, no weighted-average to replay).
                for _ch in fresh["holdings"]:
                    if _ch["ticker"].upper() == "CASH":
                        if _del_action == "BUY":      # was a deposit — take it back out
                            _ch["qty"] = float(_ch["qty"]) - _del_qty
                        elif _del_action == "SELL":   # was a withdrawal — give it back
                            _ch["qty"] = float(_ch["qty"]) + _del_qty
                        break
            else:
                # Deleting a trade used to only remove it from the Trade
                # Journal, leaving the Holdings table's qty/acb_usd (and
                # CASH) completely unaware anything changed — reported
                # live as a real inconsistency.
                #
                # DELIBERATELY reverses just THIS trade's own contribution
                # against the CURRENT qty/acb_usd, rather than replaying
                # the ticker's full trade history from scratch. A full
                # replay would be mathematically exact IF the trade log is
                # a complete, accurate record of how the holding reached
                # its current state — but that assumption can be wrong:
                # this app's own holdings have needed MANUAL qty/acb_usd
                # corrections straight in the Google Sheet (e.g. after a
                # stock split the trade log's own units didn't account
                # for), and a full replay would silently throw that manual
                # fix away and regenerate the OLD, already-diagnosed-wrong
                # number the moment any old trade for that ticker gets
                # deleted. Reversing only this one trade's delta against
                # whatever the CURRENT (possibly manually-corrected)
                # state is bounds the damage to just this trade even in
                # that situation, and is exactly correct for the most
                # common case anyway (deleting the most recently-logged
                # trade for a ticker with no manual intervention).
                _holding = next((h for h in fresh["holdings"] if h["ticker"].upper() == _del_ticker), None)
                if _holding is not None:
                    _old_qty = float(_holding.get("qty") or 0)
                    _old_acb = float(_holding.get("acb_usd") or 0)
                    if _del_action == "BUY":
                        _new_qty = _old_qty - _del_qty
                        _old_cost = _old_qty * _old_acb
                        _new_cost = _old_cost - (_del_qty * _del_price)
                        _new_acb = (_new_cost / _new_qty) if _new_qty > 0 else 0.0
                    elif _del_action == "SELL":
                        # A sell never changes acb_usd in the first place
                        # (the remaining shares' average cost is unaffected
                        # by selling some) — undoing one doesn't either.
                        _new_qty = _old_qty + _del_qty
                        _new_acb = _old_acb
                    else:
                        _new_qty, _new_acb = _old_qty, _old_acb
                    _holding["qty"] = max(0.0, _new_qty)
                    _holding["acb_usd"] = _new_acb
                elif _del_action == "BUY":
                    # Position had been fully sold/removed from holdings,
                    # but deleting one of its old BUYs now shows it should
                    # still exist. Nothing to "reverse against" here (no
                    # current state) — reconstruct a holding directly from
                    # this one trade (best-guess type; the next load's
                    # prune_zero_holdings/sort_holdings handle the rest
                    # normally). An undone SELL with no current holding is
                    # left alone — there's no reliable prior state to
                    # restore it to.
                    _inferred_type = (
                        "stock" if _del_ticker in KNOWN_STOCKS
                        else "etf" if _del_ticker in KNOWN_ETFS
                        else "crypto"
                    )
                    fresh["holdings"].append({
                        "name": _del_ticker, "ticker": _del_ticker, "type": _inferred_type,
                        "qty": _del_qty, "acb_usd": _del_price,
                        "target_pct": 0, "target_pct_2": 0, "target_pct_3": 0, "fixed_pct": 0,
                    })

                # Reverse the deleted trade's OWN direct CASH impact —
                # just this one trade's effect, not a full cash-history
                # replay (that would also need every OTHER ticker's own
                # buy/sell funding, a much bigger reconstruction).
                _cash_delta = 0.0
                if _del_action == "BUY" and _del_funding == "cash":
                    _cash_delta = _del_qty * _del_price       # give back what was spent
                elif _del_action == "SELL":
                    _cash_delta = -(_del_qty * _del_price)    # take back the credited proceeds
                if _cash_delta:
                    for _ch in fresh["holdings"]:
                        if _ch["ticker"].upper() == "CASH":
                            _ch["qty"] = float(_ch["qty"]) + _cash_delta
                            break
                # NOTE: deliberately NOT touching realized_pnl_total here,
                # even for a deleted SELL with a stored realized_pnl —
                # that total only ever accumulates at the moment a
                # position is fully REMOVED from holdings (see the
                # "Remove from portfolio" button), never per-SELL. If this
                # ticker is still actively held, its realized_pnl was
                # never folded in, so there's nothing to reverse; if it
                # had already been removed (and got re-added above),
                # there's no reliable way to tell whether THIS trade's pnl
                # was part of what got folded in at that past removal —
                # guessing wrong would risk a worse inconsistency than
                # leaving realized_pnl_total alone.

            save_portfolio(fresh)
            st.session_state["portfolio_cache"] = fresh
        st.query_params.clear()
        st.rerun()

    # ── Header ──
    _btc_svg = '<svg width="36" height="36" viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg" style="vertical-align:middle;margin-right:10px;flex-shrink:0;"><circle cx="16" cy="16" r="16" fill="#f7931a"/><path d="M22.1 14.3c.3-2-1.2-3.1-3.3-3.8l.7-2.7-1.6-.4-.6 2.6-1.3-.3.6-2.6-1.6-.4-.7 2.7-1-.3v-.1l-2.2-.5-.4 1.7s1.2.3 1.2.3c.6.2.8.6.7 1l-.7 2.9v.1L11 17.9c-.1.3-.4.8-1.1.6 0 0-1.2-.3-1.2-.3l-.8 1.8 2.1.5 1.1.3-.7 2.7 1.6.4.7-2.7 1.3.3-.7 2.7 1.6.4.7-2.7c2.7.5 4.8.3 5.6-2.1.7-2-.1-3.1-1.4-3.8.9-.3 1.7-.9 1.9-2.2zm-3.4 4.7c-.5 2-3.8.9-4.9.7l.9-3.4c1.1.3 4.5.8 4 2.7zm.5-4.7c-.5 1.8-3.3.9-4.2.7l.8-3.1c.9.2 3.8.6 3.4 2.4z" fill="white"/></svg>'
    st.markdown("""
<style>
@media (max-width: 768px) {
    /* Hide sidebar completely off-screen on mobile */
    [data-testid="stSidebar"] {
        transform: translateX(-100%) !important;
        position: fixed !important;
        z-index: 999 !important;
        width: 85vw !important;
        max-width: 320px !important;
    }
    [data-testid="stSidebar"][aria-expanded="true"] {
        transform: translateX(0) !important;
    }
    /* Hide the sidebar collapse button label text */
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    /* Main content full width on mobile */
    .main .block-container {
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
        max-width: 100vw !important;
        overflow-x: hidden !important;
    }
    .metric-card {
        padding: 12px !important;
        min-height: 80px !important;
    }
    .section-title {
        font-size: 10px !important;
    }
}
</style>
""", unsafe_allow_html=True)

    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Inter:wght@300;400;600&display=swap');
@keyframes pulse {{
    0%, 100% {{ opacity:1; box-shadow:0 0 6px #00d4aa; }}
    50% {{ opacity:0.5; box-shadow:0 0 12px #00d4aa; }}
}}
</style>
<div style="background:linear-gradient(135deg,#0a0a0a 0%,#1a1a1a 40%,#0f1923 100%);border:1px solid #333;border-radius:20px;padding:32px 40px;margin-bottom:24px;position:relative;overflow:hidden;">
    <div style="position:absolute;top:-40px;left:-40px;width:200px;height:200px;background:radial-gradient(circle,rgba(247,147,26,0.15) 0%,transparent 70%);pointer-events:none;"></div>
    <div style="position:absolute;bottom:-40px;right:-40px;width:200px;height:200px;background:radial-gradient(circle,rgba(74,158,255,0.1) 0%,transparent 70%);pointer-events:none;"></div>
    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
        <div>
            <div style="font-family:'Inter',sans-serif;font-weight:300;font-size:11px;color:#666;letter-spacing:4px;text-transform:uppercase;margin-bottom:10px;">Personal Investment Dashboard</div>
            <div style="display:flex;align-items:center;">
                {_btc_svg}
                <span style="font-family:'Orbitron',sans-serif;font-weight:900;font-size:32px;color:#f7931a;letter-spacing:-0.5px;line-height:1.1;">Charlie Vo's Portfolio</span>
            </div>
        </div>
        <div style="display:flex;flex-direction:column;align-items:flex-end;gap:8px;">
            <div style="display:flex;align-items:center;gap:8px;background:rgba(0,212,170,0.1);border:1px solid rgba(0,212,170,0.3);border-radius:20px;padding:6px 14px;">
                <div style="width:8px;height:8px;border-radius:50%;background:#00d4aa;box-shadow:0 0 6px #00d4aa;animation:pulse 2s infinite;"></div>
                <span style="font-family:'Inter',sans-serif;font-size:11px;color:#00d4aa;">LIVE</span>
            </div>
            <div style="font-family:'IBM Plex Mono',monospace;font-size:10px;color:#555;">{datetime.now().strftime('%a %b %d, %Y · %H:%M')}</div>
        </div>
    </div>
    <div style="margin-top:20px;padding-top:16px;border-top:1px solid #222;display:flex;gap:32px;">
        <div style="font-family:'Inter',sans-serif;font-weight:400;font-size:11px;color:#555;"><span style="color:#4a9eff;font-weight:600;">EQ</span> <span style="color:#888;">Stocks &amp; ETFs</span> · yfinance</div>
        <div style="font-family:'Inter',sans-serif;font-weight:400;font-size:11px;color:#555;"><span style="color:#f7931a;font-weight:600;">₿</span> <span style="color:#888;">Crypto</span> · CoinGecko</div>
        <div style="font-family:'Inter',sans-serif;font-weight:400;font-size:11px;color:#555;"><span style="color:#ffd700;font-weight:600;">FX</span> <span style="color:#888;">FX</span> · Live USD/CAD</div>
        <div style="font-family:'Inter',sans-serif;font-weight:400;font-size:11px;color:#555;"><span style="color:#ab47bc;font-weight:600;">AI</span> <span style="color:#888;">Signals</span> · Claude AI</div>
    </div>
</div>
""", unsafe_allow_html=True)

    # ── Fetch prices ──
    # Narrow, equal-width columns + use_container_width so both buttons fill
    # their column edge-to-edge — with gap="small" that leaves only the
    # column gutter between them, not empty in-column whitespace.
    col_spacer, col_privacy, col_btn = st.columns([6, 1, 1], gap="small")
    with col_privacy:
        _privacy_on = st.session_state["privacy_mode"]
        if st.button("👁‍🗨 Show" if _privacy_on else "👁 Hide",
                     help="Toggle privacy mode (hide personal figures)",
                     use_container_width=True):
            st.session_state["privacy_mode"] = not _privacy_on
            st.rerun()
    with col_btn:
        if st.button("↻ Refresh", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    tickers_to_fetch = [h["ticker"] for h in portfolio["holdings"] if h["type"] != "cash"]
    with st.spinner("Fetching live prices..."):
        prices = fetch_prices(tuple(tickers_to_fetch))

    portfolio = sidebar_editor(portfolio, prices)

    usdcad = prices.get("USDCAD", portfolio.get("usd_cad_rate", 1.38))
    # Only update the rate in session cache, do NOT save full portfolio here
    portfolio["usd_cad_rate"] = usdcad
    if "portfolio_cache" in st.session_state:
        st.session_state["portfolio_cache"]["usd_cad_rate"] = usdcad

    df, total_usd = build_holdings_df(portfolio["holdings"], prices, usdcad)
    total_cad   = total_usd * usdcad
    total_cost  = df["cost_usd"].sum()
    total_gain  = total_usd - total_cost
    _realized_pnl_total  = portfolio.get("realized_pnl_total", 0) or 0
    total_gain_combined  = total_gain + _realized_pnl_total
    total_gain_pct_combined = (total_gain_combined / total_cost * 100) if total_cost > 0 else 0.0

    # ── Top metrics ──
    prices_7d = fetch_prices_7d(
        tuple((h["ticker"], h["type"]) for h in portfolio["holdings"])
    )

    prices_1d = fetch_prices_1d(
        tuple((h["ticker"], h["type"]) for h in portfolio["holdings"])
    )

    # Per-ticker 24h % price change for the Holdings table's "24h %" column
    # — reuses prices_1d (already fetched for the portfolio-wide 24h change
    # below, CoinGecko-backed fallback included) rather than a new request.
    # None (renders as "—") for cash, or any ticker prices_1d couldn't get
    # a yesterday-price for at all.
    df["chg_1d_pct"] = df.apply(
        lambda r: ((r["price_usd"] / prices_1d[r["ticker"]] - 1) * 100)
                   if r["ticker"] in prices_1d and prices_1d[r["ticker"]] > 0 else None,
        axis=1,
    )

    # Calculate 24h portfolio value change. A ticker with no yesterday-price
    # (yfinance AND CoinGecko both failed — genuinely happened for a
    # delisted-from-Yahoo ticker with no CoinGecko fallback path, e.g. the
    # PENGU spam seen in Streamlit Cloud logs) used to fall back to `0`,
    # which made the 24h badge look like that ENTIRE position evaporated
    # overnight. Falls back to TODAY's value instead — same on both sides
    # of the comparison, so a genuinely missing data point is neutral
    # (no fake swing) rather than corrupting the result, same principle
    # calc_7d_pnl already uses (skip proportionally, don't zero-fill).
    _today_value_by_ticker = dict(zip(df["ticker"], df["value_usd"]))
    total_usd_1d = sum(
        (prices_1d[h["ticker"]] * h["qty"]) if h["ticker"] in prices_1d
        else _today_value_by_ticker.get(h["ticker"], 0)
        for h in portfolio["holdings"]
        if h["type"] != "cash"
    )
    # Add cash to yesterday's value too
    cash_usd = sum(h["qty"] for h in portfolio["holdings"] if h["type"] == "cash")
    total_usd_1d += cash_usd

    chg_1d_usd = total_usd - total_usd_1d
    chg_1d_pct = (chg_1d_usd / total_usd_1d * 100) if total_usd_1d > 0 else 0.0
    pnl_7d_usd, pnl_7d_pct, pnl_7d_coverage = calc_7d_pnl(df, prices_7d)

    def _card(bg, border, accent, body_html):
        # Collapse whitespace so markdown parser never sees 4-space-indented "code blocks"
        inner = " ".join(body_html.split())
        # Structural/typographic properties (padding, flex layout, box-sizing) live on
        # the shared .metric-card class; only the per-card accent stays inline here.
        return (f'<div class="metric-card" style="background:{bg};border:1px solid {border};'
                f'font-family:\'IBM Plex Mono\',monospace;">'
                f'<div style="height:4px;border-radius:4px 4px 0 0;background:{accent};'
                f'margin:-24px -28px 16px -28px;"></div>'
                f'{inner}</div>')

    # CARD_SUB still backs the percentage lines below (not migrated in this pass —
    # only the label / main figure / CAD line were asked to move to shared classes).
    CARD_SUB  = "font-size:13px; margin-top:2px;"

    m1, m2, m3, m4 = st.columns(4)

    # Card 1 — Total Value (GOLD)
    with m1:
        _c1d_pos   = chg_1d_usd >= 0
        _c1d_color = "#00d4aa" if _c1d_pos else "#f7931a"  # decrease matches the header "Portfolio" orange
        _c1d_sign  = "+" if _c1d_pos else ""
        _c1d_arr   = "▲" if _c1d_pos else "▼"
        st.markdown(_card(
            bg     = "linear-gradient(135deg,#2e2a1a 0%,#3a3210 50%,#403800 100%)",
            border = "#ffd700", accent = "#ffd700",
            body_html = f'<div class="metric-label" style="color:#ffd700;">Total Value (USD)</div>'
                        f'<div class="metric-value-usd">{mask(f"${total_usd:,.0f}")}</div>'
                        f'<div class="metric-value-cad" style="color:#ffe066;">{mask(f"CA${total_cad:,.0f}")}</div>'
                        f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:14px;'
                        f'color:{mask_color(_c1d_color)};margin-top:6px;font-weight:600;">'
                        f'{mask(f"{_c1d_arr} {_c1d_sign}${chg_1d_usd:,.0f} ({_c1d_sign}{chg_1d_pct:.2f}%)")} 24h</div>'
        ), unsafe_allow_html=True)

    # Card 2 — Unrealized P&L (GREEN or RED)
    with m2:
        g_pos  = total_gain_combined >= 0
        g_bg   = ("linear-gradient(135deg,#1a2e1a 0%,#1e3a1e 50%,#0f4020 100%)" if g_pos
                  else "linear-gradient(135deg,#2e1a1a 0%,#3a1e1e 50%,#401010 100%)")
        g_acc  = "#00d4aa" if g_pos else "#ff6b35"
        g_change_color = "#00d4aa" if g_pos else "#f7931a"  # % line only — decrease matches the header "Portfolio" orange
        g_sign = "+" if g_pos else ""
        g_arr  = "▲" if g_pos else "▼"
        _realized_sign = "+" if _realized_pnl_total >= 0 else ""
        _realized_sub = (
            f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;'
            f'color:#888888;margin-top:4px;">'
            f'Realized: {mask(f"{_realized_sign}${_realized_pnl_total:,.0f}")}</div>'
            if _realized_pnl_total != 0 else ""
        )
        st.markdown(_card(
            bg=g_bg, border=g_acc, accent=g_acc,
            body_html = f'<div class="metric-label" style="color:{g_acc};">Total P&amp;L (USD)</div>'
                        f'<div class="metric-value-usd">{mask(f"{g_sign}${total_gain_combined:,.0f}")}</div>'
                        f'<div class="metric-value-cad" style="color:{mask_color(g_acc)};">{mask(f"CA${g_sign}{total_gain_combined * usdcad:,.0f}")}</div>'
                        f'<div style="{CARD_SUB} color:{mask_color(g_change_color)};font-size:14px;font-weight:600;">{mask(f"{g_arr} {g_sign}{total_gain_pct_combined:.1f}%")}</div>'
                        + _realized_sub
        ), unsafe_allow_html=True)

    # Card 3 — 7-Day P&L (PURPLE always)
    with m3:
        p_pos   = pnl_7d_usd >= 0
        p_sign  = "+" if p_pos else ""
        p_arr   = "▲" if p_pos else "▼"
        p_change_color = "#00d4aa" if p_pos else "#f7931a"  # % line only — decrease matches the header "Portfolio" orange
        st.markdown(_card(
            bg     = "linear-gradient(135deg,#1e1a2e 0%,#251e3a 50%,#2d1f4a 100%)",
            border = "#ab47bc", accent = "#ab47bc",
            body_html = f'<div class="metric-label" style="color:#ab47bc;">7-Day P&amp;L (USD)</div>'
                        f'<div class="metric-value-usd">{mask(f"{p_sign}${pnl_7d_usd:,.0f}")}</div>'
                        f'<div class="metric-value-cad" style="color:#ce93d8;">{mask(f"CA${p_sign}{pnl_7d_usd * usdcad:,.0f}")}</div>'
                        f'<div style="{CARD_SUB} color:{mask_color(p_change_color)};font-size:14px;font-weight:600;">{mask(f"{p_arr} {p_sign}{pnl_7d_pct:.1f}%")}</div>'
                        f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;color:#555;margin-top:4px;">{pnl_7d_coverage}</div>'
        ), unsafe_allow_html=True)

    # Card 4 — USD/CAD Rate (BLUE)
    with m4:
        st.markdown(_card(
            bg     = "linear-gradient(135deg,#1a1a2e 0%,#16213e 50%,#0f3460 100%)",
            border = "#4a9eff", accent = "#4a9eff",
            body_html = f'<div class="metric-label" style="color:#4a9eff;">USD / CAD Rate</div>'
                        f'<div class="metric-value-usd">{usdcad:.4f}</div>'
                        f'<div class="metric-value-cad" style="color:#a0c4ff;">$1 USD = CA${usdcad:.4f}</div>'
        ), unsafe_allow_html=True)

    # ── Holdings Table ──
    st.markdown('<div class="section-title">📋 Holdings</div>', unsafe_allow_html=True)

    # Build display table
    display_rows = []
    for _, row in df.iterrows():
        gain_sign = "+" if row["gain_usd"] >= 0 else ""
        _p = row['price_usd']
        _q = row['qty']
        if row['type'] == 'cash':
            _qty_fmt = "—"
        elif _q == int(_q) and _q >= 1:
            _qty_fmt = f"{int(_q):,}"
        elif _q < 10:
            _qty_fmt = f"{_q:.4f}"
        else:
            _qty_fmt = f"{_q:.2f}"
        display_rows.append({
            "Asset":           row["ticker"],
            "Qty":             _qty_fmt,
            "Price (USD)":     (
                "—" if row['type'] == 'cash'
                else f"${_p:,.4f}" if _p < 1.0
                else f"${_p:,.2f}"
            ),
            "AVG Price (USD)": "—" if row['type'] == 'cash' else (
                f"${row['acb_usd']:,.4f}" if row['acb_usd'] < 1.0
                else f"${row['acb_usd']:,.2f}"
            ),
            "Total Cost (USD)": "—" if row['type'] == 'cash' else f"${row['cost_usd']:,.2f}",
            "Value (USD)":     f"${row['value_usd']:,.2f}",
            "Value (CAD)":     f"CA${row['value_cad']:,.2f}",
            "P&L (USD)":       f"{gain_sign}${row['gain_usd']:,.2f}  ({gain_sign}{row['gain_pct']:.1f}%)",
            "Actual %":        f"{row['alloc_pct']:.1f}%",
            "Target % 1":      f"{row['target_pct']:.1f}%",
            "Target % 2":      f"{row.get('target_pct_2', 0):.1f}%",
            "Target % 3":      f"{row.get('target_pct_3', 0):.1f}%",
        })

    display_df = pd.DataFrame(display_rows)

    # Generate HTML table with cell-level styling
    html_table = generate_holdings_table(display_df, df)
    num_rows = len(df)
    table_height = 52 + (num_rows * 57)
    components.html(html_table, height=table_height, scrolling=False)
    st.markdown(
        '<style>iframe{display:block;}</style>'
        '<div style="margin-top:-2rem;"></div>',
        unsafe_allow_html=True
    )
    st.markdown(f'<div class="update-time">Last updated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} · Auto-refresh every 60s</div>',
                unsafe_allow_html=True)

    # ── Trade Journal ──
    st.markdown('<div class="section-title">📒 Trade Journal</div>', unsafe_allow_html=True)

    trades = portfolio.get("trades", [])

    if not trades:
        st.markdown("""
<div style="text-align:center; padding:48px; color:#888;
            font-family:'IBM Plex Mono',monospace; font-size:13px;
            border: 1px dashed #333; border-radius:12px; margin:16px 0;">
    📒 No trades logged yet.<br>
    <span style="font-size:11px; color:#555;">
        Use the sidebar BUY/SELL buttons to record your first trade.
    </span>
</div>
""", unsafe_allow_html=True)
    else:
        # ── Filters ──
        # Build from trade history ∪ current holdings so a fully-sold asset
        # (e.g. MSFT, GLD) stays filterable even after it's pruned from holdings.
        unique_tickers = sorted(
            {t["ticker"] for t in trades} |
            {h["ticker"] for h in portfolio.get("holdings", [])}
        )
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            filter_ticker = st.selectbox("Asset", ["All"] + unique_tickers, key="tj_f_ticker")
        with fc2:
            filter_action = st.selectbox("Action", ["All", "BUY", "SELL"], key="tj_f_action")
        with fc3:
            filter_n = st.selectbox("Show last", [10, 25, 50, "All"], key="tj_f_n")

        # `filtered` = Asset/Action filters only, NOT limited by "Show last" —
        # this is the set the summary totals are computed from.
        filtered = sorted(trades, key=lambda x: x["date"], reverse=True)
        if filter_ticker != "All":
            filtered = [t for t in filtered if t["ticker"] == filter_ticker]
        if filter_action != "All":
            filtered = [t for t in filtered if t["action"] == filter_action]

        # `journal_rows` = filtered, then paginated by "Show last" — the table
        # only renders these rows. Pagination must never change the totals.
        journal_rows = filtered if filter_n == "All" else filtered[:filter_n]

        # Stock-split lookup for restating old BUY trades' price/qty before
        # comparing against today's price (see fetch_recent_splits' own
        # docstring for why — confirmed live via ETHA's 1-for-3 reverse
        # split on 2026-10-06). Crypto tickers (anything in COINGECKO_MAP)
        # don't have this concept, so they're skipped rather than wasting a
        # yfinance call that would just come back empty.
        _split_tickers = tuple(sorted({
            t.upper() for t in unique_tickers
            if t.upper() not in COINGECKO_MAP and t.upper() != "CASH"
        }))
        _splits_data = fetch_recent_splits(_split_tickers) if _split_tickers else {}

        # ── Table HTML ──
        def _trade_pnl(t, prices):
            """Return (pnl_usd, pnl_pct) for a trade row, or (None, None) when
            it can't be honestly computed (no fabricated numbers).
            BUY  -> unrealized P&L of this lot at the current market price.
            SELL -> realized P&L already stored on the record."""
            price_usd = t.get("price_usd") or 0
            qty       = t.get("qty") or 0

            if t["action"] == "SELL":
                realized = t.get("realized_pnl")
                if realized is None:
                    return None, None
                cost_basis = price_usd * qty - realized
                if cost_basis == 0:
                    return realized, None  # guard against division by zero
                return realized, realized / cost_basis * 100

            # BUY
            if not price_usd:
                return None, None
            ticker_u = str(t.get("ticker", "")).upper()
            current_price = prices.get(ticker_u)
            if current_price is None or current_price <= 0:
                return None, None

            # Restate this trade's price/qty for any split(s) that happened
            # AFTER it was logged — otherwise a pre-split price gets
            # compared straight against today's post-split price, which is
            # exactly what turned a real ~-8% loss into a displayed "+176%
            # P&L" for a 9/24 ETHA buy made before its 10/6 reverse split.
            adj_price = price_usd
            adj_qty   = qty
            for _split_date, _ratio in _splits_data.get(ticker_u, []):
                if _ratio and _split_date > t.get("date", ""):
                    adj_price /= _ratio
                    adj_qty   *= _ratio

            pnl_usd = (current_price - adj_price) * adj_qty
            pnl_pct = (current_price / adj_price - 1) * 100
            return pnl_usd, pnl_pct

        # ── Single unified table, delete link as the last column ──
        # RENDER-ONLY: reads journal_rows/prices only, calls no storage
        # write of any kind itself. The 🗑 link's click is handled by the
        # st.query_params check near the top of main() (see there for the
        # actual delete/save code) — nothing here writes anything.
        _tj_table_html = generate_trade_journal_table_light(journal_rows, prices, _trade_pnl)
        # st.markdown, not components.html — the delete link's click was
        # silently doing nothing (reported live): components.html()
        # renders in a sandboxed iframe missing allow-top-navigation /
        # allow-top-navigation-by-user-activation, which browsers enforce
        # by blocking a target="_top" navigation from inside it with no
        # visible error. This table has no JS of its own (unlike Holdings,
        # which needs components.html for its click-to-sort script to
        # actually run), so there's no reason to pay that iframe cost here
        # — st.markdown renders straight into the main page, where a plain
        # same-page link navigates normally. Also drops the iframe height
        # calculation/CSS workaround entirely, since markdown content
        # sizes itself naturally instead of needing a fixed iframe height.
        st.markdown(_tj_table_html, unsafe_allow_html=True)

        # ── Summary totals ──
        # Computed from `filtered` (Asset/Action filters only) so the "Show
        # last" pagination control never changes them — it only limits what's
        # rendered in the table above.
        def _summary_line(label, pairs):
            """pairs: list of (pnl_usd, cost_basis_usd) — cost_basis lets us
            show an aggregate % alongside the $ total, same bold-$/light-%
            convention as the P&L column above."""
            n = len(pairs)
            if n == 0:
                return f'{label}: <span style="color:#666;">—</span>'
            total = sum(p for p, _ in pairs)
            total_cost = sum(c for _, c in pairs)
            color = mask_color("#00d4aa" if total >= 0 else "#ff6b35")  # same as the P&L column
            sign  = "+" if total >= 0 else "-"
            plural = "trade" if n == 1 else "trades"
            amount_str = f"{sign}${abs(total):,.2f}"
            pct_html = ""
            if total_cost > 0:
                pct_str = f" ({sign}{abs(total / total_cost * 100):.1f}%)"
                pct_html = f'<span style="color:{color}; font-weight:300;">{mask(pct_str)}</span>'
            count_str  = f"(from {n} {plural})"
            return (
                f'{label}: <span style="color:{color}; font-weight:700;">{mask(amount_str)}</span>'
                f'{pct_html} '
                f'<span style="color:#888; font-size:11px;">{mask(count_str)}</span>'
            )

        # (pnl, cost_basis) pairs — cost_basis is what makes the aggregate %
        # possible. SELL: cost_basis = total proceeds minus the realized P&L
        # already netted into it. BUY: cost_basis is just the trade's own
        # total_usd (what was actually paid for that lot).
        _realized_pairs = [
            (t["realized_pnl"], t["total_usd"] - t["realized_pnl"])
            for t in filtered
            if t["action"] == "SELL" and t.get("realized_pnl") is not None
        ]

        _held_tickers = {h["ticker"].upper() for h in portfolio.get("holdings", [])}
        _unrealized_pairs = []
        for t in filtered:
            if t["action"] != "BUY":
                continue
            if str(t.get("ticker", "")).upper() not in _held_tickers:
                continue  # fully sold / not currently held -> no open position
            _pnl_usd, _ = _trade_pnl(t, prices)
            if _pnl_usd is None:
                continue  # current_price unavailable, or price_usd 0/missing
            _unrealized_pairs.append((_pnl_usd, t["total_usd"]))

        st.markdown(
            '<div style="text-align:right; padding:10px 12px; margin-top:-1px; '
            'font-family:\'IBM Plex Mono\',monospace; font-size:12px; color:#888; '
            'line-height:2;">'
            + _summary_line("Total realized P&amp;L (SELL)", _realized_pairs) + '<br>'
            + _summary_line("Total unrealized P&amp;L (BUY)", _unrealized_pairs) +
            '</div>',
            unsafe_allow_html=True,
        )

        # ── Insights ──
        sell_trades_full = [t for t in trades if t["action"] == "SELL" and t["realized_pnl"] is not None]
        if len(sell_trades_full) >= 3:
            from collections import Counter, defaultdict

            ticker_counts = Counter(t["ticker"] for t in trades)
            top_ticker, top_count = ticker_counts.most_common(1)[0]
            st.info(f"📊 Most active: {top_ticker} ({top_count} trades)")

            emotion_pnl = defaultdict(list)
            for t in sell_trades_full:
                emotion_pnl[t["emotion"]].append(t["realized_pnl"])
            emotion_avg = {e: sum(v)/len(v) for e, v in emotion_pnl.items()}
            best_emotion = max(emotion_avg, key=emotion_avg.get)
            st.success(f"💪 Best mindset: '{best_emotion}' trades avg +${emotion_avg[best_emotion]:,.0f} P&L")

            strategy_pnl = defaultdict(list)
            for t in sell_trades_full:
                strategy_pnl[t["strategy"]].append(t["realized_pnl"])
            strategy_avg = {s: sum(v)/len(v) for s, v in strategy_pnl.items()}
            if len(strategy_avg) >= 2:
                best_strat  = max(strategy_avg, key=strategy_avg.get)
                worst_strat = min(strategy_avg, key=strategy_avg.get)
                st.info(f"🏆 Best strategy: {best_strat} · ⚠️ Review: {worst_strat}")

    # ── Charts ──
    st.markdown('<div class="section-title">📊 Allocation Analysis</div>',
                unsafe_allow_html=True)

    with st.spinner("Loading volatility data..."):
        try:
            _vol_data = fetch_all_30d_vols()
        except Exception:
            _vol_data = {}

    # Row 1: Cost vs Value + PnL by Asset
    # Charts always render — when privacy mode is on, each chart function
    # strips its own asset names / dollar figures / percentages internally
    # (see is_privacy_on() branches inside cost_vs_value_chart, risk_reward_chart, etc.)
    ch1, ch2 = st.columns(2)
    with ch1:
        try:
            _cv_fig = cost_vs_value_chart(df)
            if _cv_fig:
                st.plotly_chart(_cv_fig, use_container_width=True, key="alloc_cost_value_v1")
        except Exception as e:
            st.caption(f"Cost vs Value error: {e}")
    with ch2:
        try:
            st.plotly_chart(waterfall_pnl_chart(df),
                            use_container_width=True, key="alloc_wf_v2")
        except Exception as e:
            st.caption(f"Waterfall error: {e}")

    # Row 2: Recovery Road + Heatmap
    ch3, ch4 = st.columns(2)
    with ch3:
        try:
            st.plotly_chart(recovery_road_chart(df),
                            use_container_width=True, key="alloc_recovery_v1")
        except Exception as e:
            st.caption(f"Recovery road error: {e}")
    with ch4:
        try:
            st.plotly_chart(portfolio_heatmap(df),
                            use_container_width=True, key="alloc_heatmap_v1")
        except Exception as e:
            st.caption(f"Heatmap error: {e}")

    # Row 3: Risk/Reward + Risk Position Sizing
    ch5, ch6 = st.columns(2)
    with ch5:
        try:
            st.plotly_chart(risk_reward_chart(df, vol_data=_vol_data),
                            use_container_width=True,
                            key="alloc_rr_v2")
        except Exception as e:
            st.caption(f"Risk/Reward error: {e}")
    with ch6:
        try:
            st.plotly_chart(risk_position_sizing_chart(df),
                            use_container_width=True, key="alloc_risk_pos_v1")
        except Exception as e:
            st.caption(f"Risk position chart error: {e}")

    # ── PnL History ──
    st.markdown('<div class="section-title">📈 PnL History (30 Days)</div>',
                unsafe_allow_html=True)

    holdings_json = json.dumps(portfolio["holdings"])

    holdings_hash = str(hash(holdings_json))[:8]
    with st.spinner("Loading price history..."):
        dates, portfolio_values = fetch_historical_pnl(holdings_json, usdcad, _bust=holdings_hash)
        start_date = dates[0] if dates is not None else None
        btc_data, sp500_data, gold_data = fetch_benchmark(start_date) if start_date else (None, None, None)

    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        fig1 = pnl_line_chart(dates, portfolio_values, total_cost)
        if fig1:
            st.plotly_chart(fig1, use_container_width=True)

    with col_chart2:
        fig2 = pct_return_chart(dates, portfolio_values, btc_data, sp500_data, gold_data)
        if fig2:
            st.plotly_chart(fig2, use_container_width=True)

    # ── Auto-refresh ──
    auto = st.checkbox("⏱ Auto-refresh every 60 seconds", value=False)
    if auto:
        st.markdown(
            '<meta http-equiv="refresh" content="60">',
            unsafe_allow_html=True
        )
        st.caption("🔄 Page will auto-refresh in 60 seconds")

    # ── Stock Fundamentals ──
    st.markdown('<div class="section-title">📊 Stock Health Monitor</div>', unsafe_allow_html=True)
    holding_tickers = {h["ticker"].upper() for h in portfolio["holdings"]}
    stock_tickers   = tuple(
        h["ticker"] for h in portfolio["holdings"]
        if h.get("type") == "stock"
    )
    # Merge user stock holdings + Mag 8 (deduplicated, holdings first)
    all_fund_tickers = tuple(
        t for t in list(stock_tickers) + [t for t in MAG8_TICKERS if t not in stock_tickers]
    )
    if all_fund_tickers:
        with st.spinner("Loading fundamentals..."):
            # BUG FIX: this key used to include minutes ("-%H-%M"), so it
            # changed every single minute — with the page's 60s auto-
            # refresh, that meant fetch_stock_fundamentals() NEVER actually
            # hit its own cache; every refresh re-ran a fresh yfinance call
            # for every ticker, exactly the kind of rapid repeated
            # hammering that gets yfinance rate-limited. Hour granularity
            # still busts the cache key once an hour on its own, on
            # purpose — but the function's own ttl=900 (15min, see its
            # decorator) is what actually bounds how long a bad cached
            # result can survive now, independent of this string.
            cache_bust = datetime.now().strftime("%Y-%m-%d-%H")
            try:
                fund_data = fetch_stock_fundamentals(all_fund_tickers, cache_hour=cache_bust)
            except Exception as e:
                # Previously silent — and the prime suspect for why
                # fetch_stock_fundamentals()'s own unconditional entry-
                # marker print() never showed up even on a confirmed fresh
                # cold restart (ruling out a stale cache): if the
                # exception happens in Streamlit's OWN wrapping/hashing of
                # this call (e.g. an incompatibility surfaced by whatever
                # streamlit version this particular `pip install` resolved
                # to — requirements.txt pins no upper bound, so the
                # installed version can drift between redeploys) rather
                # than inside the function body, execution never reaches
                # that print at all, and this bare `except` swallowed the
                # one piece of evidence that would show it. Logging the
                # real exception type/message here is the only way to
                # tell "the function body failed" apart from "the function
                # was never actually entered."
                print(f"[Stock Fundamentals] fetch_stock_fundamentals() call itself raised "
                      f"{type(e).__name__}: {e}")
                # Every ticker failed and fetch_stock_fundamentals raised
                # rather than let that get cached for the full hour (see
                # its docstring) — placeholder entries here so the merge
                # loop below still runs per-ticker and can backfill from
                # _LAST_GOOD_FUNDAMENTALS.
                fund_data = {t: {"_error": "batch fetch failed"} for t in all_fund_tickers}
            # Last-known-good fallback, same idea as the Crypto Health
            # Monitor's (see _LAST_GOOD_FUNDAMENTALS's comment): a ticker
            # that failed to fetch this cycle keeps showing its last real
            # numbers instead of a blank row. A per-field merge, not a
            # whole-ticker swap, so a ticker that got SOME fields still
            # gets the missing ones backfilled if we have them.
            for _tkr, _d in fund_data.items():
                _last = _LAST_GOOD_FUNDAMENTALS.get(_tkr, {})
                if "_error" in _d:
                    if _last:
                        fund_data[_tkr] = dict(_last)
                    continue
                for _field, _val in _d.items():
                    if _val is None and _field in _last:
                        _d[_field] = _last[_field]
                _LAST_GOOD_FUNDAMENTALS.setdefault(_tkr, {}).update(
                    {k: v for k, v in _d.items() if v is not None}
                )
        # Height scales with the actual row count so it never clips when
        # tickers are added/removed later. Every row now carries at least
        # one two-line cell (Market Cap; Rev Growth can add a second), so
        # the per-row height has to fit two stacked badge lines, not one.
        HEADER_HEIGHT = 44   # column title row + sub-label row
        ROW_HEIGHT    = 56   # per-row: two-line cells (Market Cap / Rev Growth)
        BOTTOM_BUFFER = 16   # cushion so the last row's border/padding never clips
        num_rows = len(all_fund_tickers)
        table_height = HEADER_HEIGHT + (num_rows * ROW_HEIGHT) + BOTTOM_BUFFER
        components.html(
            generate_fundamentals_table(fund_data, holding_tickers, MAG8_TICKERS),
            height=table_height,
            scrolling=False,
        )
        st.markdown('<div style="margin-top:-2rem;"></div>', unsafe_allow_html=True)
        _fh_status = "Finnhub 🔑" if _FINNHUB_API_KEY else "Finnhub ⚠"
        st.caption(f"📡 yfinance · {_fh_status}")
    else:
        st.caption("No stock holdings found.")

    # ── Crypto Health Monitor ──
    # Show for any holding that maps to HEALTH_MONITOR_MAP (IBIT→BTC, ETHA→ETH, SOL, LINK),
    # PLUS anything in CRYPTO_WATCHLIST even without an actual position —
    # watch-only rows are visually marked (see "👁" in generate_crypto_health_table).
    _map_order = list(HEALTH_MONITOR_MAP.keys())
    _held_tickers = {h["ticker"] for h in portfolio["holdings"]}
    watchlist_tickers = tuple(t for t in CRYPTO_WATCHLIST if t in HEALTH_MONITOR_MAP and t not in _held_tickers)
    monitor_tickers = tuple(
        t for t in _map_order if t in _held_tickers
    ) + watchlist_tickers
    if monitor_tickers:
        st.markdown('<div class="section-title">⛓️ Crypto Health Monitor</div>',
                    unsafe_allow_html=True)

        with st.spinner("Loading crypto market data..."):
            # fetch_crypto_global / fetch_all_ath now raise on TOTAL failure
            # instead of returning an all-None
            # dict — st.cache_data only caches a successful return, so a
            # dict full of Nones would otherwise get cached as "the
            # answer" for the whole ttl (5min/30min/1h), guaranteeing N/A
            # for that whole window even if CoinGecko recovers seconds
            # later. Catching the exception here and starting from an
            # empty dict lets the per-field fallback below (which was
            # already in place) do its job on every kind of failure, not
            # just a partial one.
            try:
                global_data = fetch_crypto_global()
            except Exception as _e:
                global_data = {"_debug_error": f"{type(_e).__name__}: {_e}"}
            try:
                global_data.update(fetch_fear_greed())
            except Exception:
                pass  # fng_value/fng_label just stay missing — backfilled below
            for _gf in ("fng_value", "fng_label", "btc_dom", "total_mcap",
                        "mcap_change", "total_2", "total_2_change"):
                global_data.setdefault(_gf, None)

            try:
                ath_data = fetch_all_ath()
            except Exception:
                ath_data = {}
            for _entry in HEALTH_MONITOR_MAP.values():
                ath_data.setdefault(_entry["coingecko_id"], None)

            vol_data     = fetch_all_30d_vols()
            etf_flow_raw = fetch_etf_netflow()

            # CoinGecko's /global and per-coin endpoints are occasionally
            # flaky even with retries/timeouts tuned — these numbers don't
            # swing fast minute to minute, so falling back to the last
            # successfully-fetched value (instead of showing N/A / "—") is
            # a much better experience than blanking out on a transient
            # hiccup. Module-level globals (see _LAST_GOOD_CRYPTO_GLOBAL /
            # _LAST_GOOD_ATH definitions) — st.session_state does NOT
            # survive the page's meta-refresh (a real full reload, new
            # session every time), so it never actually held onto a value.
            for _k, _v in global_data.items():
                if _k == "_debug_error":
                    continue  # diagnostic only, never a "good" value to cache/reuse
                if _v is None and _k in _LAST_GOOD_CRYPTO_GLOBAL:
                    global_data[_k] = _LAST_GOOD_CRYPTO_GLOBAL[_k]
            _LAST_GOOD_CRYPTO_GLOBAL.update({
                k: v for k, v in global_data.items() if v is not None and k != "_debug_error"
            })

            for _k, _v in ath_data.items():
                if _v is None and _k in _LAST_GOOD_ATH:
                    ath_data[_k] = _LAST_GOOD_ATH[_k]
            _LAST_GOOD_ATH.update({k: v for k, v in ath_data.items() if v is not None})
            coin_data    = fetch_crypto_health(
                monitor_tickers,
                json.dumps(ath_data, sort_keys=True),
                json.dumps(vol_data, sort_keys=True),
            )
            # Inject ETF netflow into coin_data — value + the date it's
            # actually from (see fetch_etf_netflow's docstring: this is no
            # longer silently substituting an older day's number).
            for holding_ticker, d in coin_data.items():
                entry = HEALTH_MONITOR_MAP.get(holding_ticker.upper(), {})
                cg_id = entry.get("coingecko_id")
                if cg_id:
                    _etf = etf_flow_raw.get(cg_id) or {}
                    d["etf_netflow"]      = _etf.get("value")
                    d["etf_netflow_date"] = _etf.get("date")

            # Same last-known-good fallback as global_data/ath_data above,
            # but per-ticker/per-field — covers Funding Rate, OI Change,
            # Long/Short, ETF Netflow, 30d Vol (From ATH is already filled
            # in via ath_data before fetch_crypto_health() even runs).
            # `prev_coin_data` is a snapshot of the PRE-update cache — the
            # last cycle's real values — kept so the table can draw ↑/↓
            # trend arrows (this cycle vs the previous one) on top of it.
            prev_coin_data = {}
            for _tkr, _d in coin_data.items():
                _last = _LAST_GOOD_COIN_DATA.get(_tkr, {})
                prev_coin_data[_tkr] = dict(_last)
                for _field, _val in _d.items():
                    if _val is None and _field in _last:
                        _d[_field] = _last[_field]
                _LAST_GOOD_COIN_DATA.setdefault(_tkr, {}).update(
                    {k: v for k, v in _d.items() if v is not None}
                )

        # --- Global Banner ---
        fng_val  = global_data.get("fng_value")
        btc_dom  = global_data.get("btc_dom")
        t_mcap   = global_data.get("total_mcap")
        mcap_chg = global_data.get("mcap_change")

        # Fear & Greed color
        if fng_val is not None:
            if fng_val <= 25:   fng_color, fng_label = "#00d4aa", f"{fng_val} — Extreme Fear 😨"
            elif fng_val <= 45: fng_color, fng_label = "#4a9eff", f"{fng_val} — Fear 😟"
            elif fng_val <= 55: fng_color, fng_label = "#ffd700", f"{fng_val} — Neutral 😐"
            elif fng_val <= 75: fng_color, fng_label = "#ff9500", f"{fng_val} — Greed 😏"
            else:               fng_color, fng_label = "#ff6b35", f"{fng_val} — Extreme Greed 🤑"
        else:
            fng_color, fng_label = "#888888", "N/A"

        # BTC dominance color
        if btc_dom is not None:
            if btc_dom < 40:   dom_color, dom_label = "#00d4aa", f"{btc_dom:.1f}% — Alt Season 🚀"
            elif btc_dom < 55: dom_color, dom_label = "#ffd700", f"{btc_dom:.1f}% — Balanced ⚖️"
            else:              dom_color, dom_label = "#ff9500", f"{btc_dom:.1f}% — BTC Dominates 👑"
        else:
            dom_color, dom_label = "#888888", "N/A"

        # Market cap
        mcap_str = f"${t_mcap/1e12:.2f}T" if t_mcap else "N/A"
        if mcap_chg is not None:
            chg_color = "#00d4aa" if mcap_chg >= 0 else "#ff6b35"
            chg_str   = f"{'+' if mcap_chg >= 0 else ''}{mcap_chg:.2f}% (24h)"
        else:
            chg_color, chg_str = "#888888", ""

        st.markdown("""
<style>
[data-testid="stHorizontalBlock"] > div {
    display: flex;
    flex-direction: column;
}
[data-testid="stHorizontalBlock"] > div > div {
    flex: 1;
    height: 100%;
}
</style>
""", unsafe_allow_html=True)

        def _crypto_card(color, title, value, value_color, sub, sub_color="#555555", value_size="22px"):
            return (
                f'<div style="background:linear-gradient(135deg,#0f0f0f 0%,#1a1a1a 100%);'
                f'border:1px solid {color};border-radius:16px;padding:0;overflow:hidden;'
                f'height:100%;box-sizing:border-box;">'
                f'<div style="height:4px;background:{color};"></div>'
                f'<div style="padding:20px 24px;">'
                f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:11px;color:{color};'
                f'text-transform:uppercase;letter-spacing:1.5px;margin-bottom:12px;">{title}</div>'
                f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:{value_size};'
                f'font-weight:700;color:{value_color};">{value}</div>'
                f'<div style="font-family:\'IBM Plex Mono\',monospace;font-size:10px;'
                f'color:{sub_color};margin-top:8px;">{sub}</div>'
                f'</div></div>'
            )

        _t2 = global_data.get("total_2") or 0
        _t2_str = f"${_t2/1e12:.2f}T" if _t2 >= 1e12 else (f"${_t2/1e9:.1f}B" if _t2 >= 1e9 else "N/A")

        b1, b2, b3, b4 = st.columns(4)
        with b1:
            st.markdown(_crypto_card(
                color=fng_color,
                title="Fear &amp; Greed Index",
                value=fng_label,
                value_color=fng_color,
                sub="Updated every 5 min",
            ), unsafe_allow_html=True)
        # The raw exception text (HTTP 429 body, JSON error payload, etc.)
        # used to be dumped straight into these cards' subtitles — useful
        # while root-causing the N/A issue, but a 3-line wall of raw JSON
        # under a metric card is not something an end user needs to see on
        # every rate-limit blip. It's logged to the server console instead
        # (visible in Streamlit Cloud's log viewer if this ever needs
        # debugging again), and the UI just shows a short, calm label. This
        # only shows in place of a real number when there's ALSO no
        # _LAST_GOOD_CRYPTO_GLOBAL value to fall back on yet (i.e. no
        # successful fetch at all since this process started) — normally
        # brief, since the very next 5-minute cycle usually succeeds.
        _dbg = global_data.get("_debug_error")
        if _dbg:
            print(f"[Crypto Health Monitor] CoinGecko /global fetch failed: {_dbg}")
        _no_history_sub = "Rate limited — retrying…"
        with b2:
            _dom_sub = "Alt season &lt;40% · BTC dominates &gt;55%"
            _dom_sub_color = "#555555"
            if btc_dom is None:
                _dom_sub, _dom_sub_color = _no_history_sub, "#888888"
            st.markdown(_crypto_card(
                color=dom_color,
                title="BTC Dominance",
                value=dom_label,
                value_color=dom_color,
                sub=_dom_sub,
                sub_color=_dom_sub_color,
            ), unsafe_allow_html=True)
        with b3:
            _mcap_sub, _mcap_sub_color = chg_str, chg_color
            if t_mcap is None:
                _mcap_sub, _mcap_sub_color = _no_history_sub, "#888888"
            st.markdown(_crypto_card(
                color=chg_color,
                title="Total Crypto Market Cap",
                value=mcap_str,
                value_color="#ffffff",
                sub=_mcap_sub,
                sub_color=_mcap_sub_color,
                value_size="28px",
            ), unsafe_allow_html=True)
        _t2_chg = global_data.get("total_2_change")
        if _t2_chg is not None:
            _t2_chg_color = "#00d4aa" if _t2_chg >= 0 else "#ff6b35"
            _t2_chg_str   = f"{'+' if _t2_chg >= 0 else ''}{_t2_chg:.2f}% (24h)"
        else:
            _t2_chg_color, _t2_chg_str = "#888888", "—"
        with b4:
            _t2_sub, _t2_sub_color = _t2_chg_str, _t2_chg_color
            if global_data.get("total_2") is None:
                _t2_sub, _t2_sub_color = _no_history_sub, "#888888"
            st.markdown(_crypto_card(
                color="#ab47bc",
                title="Total Mcap Excl. BTC &amp; ETH",
                value=_t2_str,
                value_color="#ffffff",
                sub=_t2_sub,
                sub_color=_t2_sub_color,
                value_size="28px",
            ), unsafe_allow_html=True)

        # --- Per-Coin Health Table ---
        if coin_data:
            # Row/legend heights bumped: the Action column's reason text
            # regularly wraps to 2 lines now (e.g. "heavy ETF outflow
            # -258.2M · elevated funding +0.0100%"), and the trailing
            # "Action guide" legend block (added after the table, inside
            # generate_crypto_health_table's returned HTML) wasn't counted
            # at all before — both together made the iframe too short and
            # clipped the legend off the bottom.
            HEADER_HEIGHT = 60   # column title row + sub-label row
            ROW_HEIGHT    = 72   # per-row: multi-line Action reason + badges
            LEGEND_HEIGHT = 50   # "Action guide: ACCUMULATE/HOLD/WATCH/REDUCE" block
            n_rows = len(coin_data)
            table_height = HEADER_HEIGHT + (n_rows * ROW_HEIGHT) + LEGEND_HEIGHT
            components.html(
                generate_crypto_health_table(coin_data, fng_val, btc_dom, prev_coin_data, watchlist_tickers),
                height=table_height,
                scrolling=False,
            )
            st.markdown('<div style="margin-top:-2rem;"></div>', unsafe_allow_html=True)
            _cg_status = "CoinGecko 🔑" if _COINGECKO_API_KEY else "CoinGecko ⚠"
            st.caption(
                f"📡 Bitget · OKX · {_cg_status} · yfinance · Farside · "
                f"Updated: {datetime.now().strftime('%H:%M:%S')}"
            )
        # --- Insight callouts ---
        if fng_val is not None and fng_val > 80:
            st.warning("🤑 Extreme Greed — high risk of correction, consider reducing")
        elif fng_val is not None and fng_val < 20:
            st.info("😨 Extreme Fear — historically strong accumulation zone")
        if btc_dom is not None and btc_dom > 58:
            st.warning("👑 BTC dominance >58% — altcoins likely to underperform, rotate to BTC")
        for holding_ticker, d in coin_data.items():
            fr      = d.get("funding_rate")
            display = d.get("display", holding_ticker)
            if fr is not None and fr > 0.01:
                st.warning(f"⚠️ {display}: Very high funding ({fr:+.4f}%) — long squeeze risk, consider reducing")


if __name__ == "__main__":
    main()
