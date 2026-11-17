"""Weekly Google search volume (Google Trends) per ticker, US, "Finance" category.

Following Da, Engelberg & Gao (2011), the search term is the ticker symbol as it was at the time
(FB before 2022, META after), restricted to the Finance category (cat=7) to reduce ambiguity.

Trends returns weekly data only for ranges up to ~5 years, and each request is rescaled to 0-100.
We therefore query overlapping windows and never stitch them: the abnormal measure
log(1+SVI) - median(previous 8 weeks) is computed *inside* one window, where the scale is fixed.
Each week uses the latest window that contains it with at least 10 earlier weeks.

Google weeks run Sunday..Saturday (labelled by the Sunday S). Data for that week is complete after
Saturday, so it is used for the trade on Friday S + 12 days (about 6 days staler than Wikipedia).

Uses the unofficial `pytrends` client (pytrends' own retry option is broken with current urllib3,
so retries/backoff are handled here). Every (ticker, window) result is cached, so runs resume.
"""

from __future__ import annotations

import random
import time

import numpy as np
import pandas as pd
from tqdm import tqdm

from .config import PROCESSED, RAW
from .prices import SPELL_SYMBOLS

CACHE = RAW / "google_trends.parquet"   # keyword, window, gweek, svi
ABN = PROCESSED / "google_abnormal.parquet"  # keyword, week (trade Friday), svi, abn_google
WINDOWS = [("2015-01-01", "2019-12-31"), ("2019-01-01", "2023-12-31"), ("2022-01-01", None)]
CATEGORY = 7  # Finance
GEO = "US"
BASELINE_WEEKS = 8
MIN_BASELINE = 6
MIN_BASE_SVI = 3  # median SVI below this = mostly zeros (below Google's privacy threshold)

# Tickers that are common words or very short: search volume is dominated by non-investors even
# within the Finance category. Kept, but flagged so results can be shown with and without them.
AMBIGUOUS_WORDS = {
    "ALL", "ARE", "BALL", "BIG", "CAT", "COST", "DAY", "FAST", "FIVE", "GAS", "HAS", "HOT", "IT",
    "KEY", "LOW", "MAR", "NOW", "ON", "PAYX", "PEAK", "POOL", "SEE", "TEL", "WAT", "WELL", "AIR",
    "BEN", "CB", "DE", "DD", "EL", "ES", "GE", "GL", "HD", "IP", "IR", "KO", "MA", "MO", "MS",
    "PG", "PH", "PM", "RE", "SO", "TT", "UA", "WM", "WY", "ZION", "ARES", "BRO", "CAR", "COO",
    "DOC", "EG", "EXE", "GEN", "HAL", "HUM", "JOY", "LEN", "LIN", "MAS", "NEE", "OKE", "ROK",
    "SNA", "TAP", "TECH", "VIA", "WEC", "WAB", "BBY", "CI", "ED", "LH", "LW", "NI", "PSA", "TER",
}


def is_ambiguous(ticker: str) -> bool:
    return len(ticker) <= 2 or ticker in AMBIGUOUS_WORDS


def search_term(ticker: str) -> str:
    return ticker.replace(".", " ")  # BRK.B -> "BRK B"


def _windows(today: pd.Timestamp) -> list[tuple[str, str]]:
    end = (today - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return [(a, b or end) for a, b in WINDOWS]


def jobs() -> pd.DataFrame:
    """(keyword, window) pairs needed: windows overlapping each spell (incl. a 10-week lead-in)."""
    ss = pd.read_parquet(SPELL_SYMBOLS).dropna(subset=["symbol"])
    wins = _windows(pd.Timestamp.today().normalize())
    rows = []
    for r in ss.itertuples(index=False):
        s = r.start - pd.Timedelta(weeks=10)
        e = r.end if pd.notna(r.end) else pd.Timestamp.today()
        for a, b in wins:
            if pd.Timestamp(a) <= e and pd.Timestamp(b) >= s:
                rows.append((search_term(r.ticker), a, b))
    return pd.DataFrame(rows, columns=["keyword", "win_start", "win_end"]).drop_duplicates()


def fetch(max_requests: int | None = None, pause: float = 1.5) -> pd.DataFrame:
    from pytrends.request import TrendReq  # optional dependency, only needed for fetching

    have = pd.read_parquet(CACHE) if CACHE.exists() else None
    done = set(zip(have["keyword"], have["win_start"])) if have is not None else set()
    todo = [j for j in jobs().itertuples(index=False) if (j.keyword, j.win_start) not in done]
    if max_requests:
        todo = todo[:max_requests]

    py = TrendReq(hl="en-US", tz=300, timeout=(10, 30))
    rows, backoff = [], 60
    pbar = tqdm(todo, desc="google trends", mininterval=10)
    for i, j in enumerate(pbar, 1):
        while True:
            try:
                py.build_payload([j.keyword], cat=CATEGORY, timeframe=f"{j.win_start} {j.win_end}", geo=GEO)
                d = py.interest_over_time()
                backoff = 60
                break
            except Exception as e:  # 429 / transient errors: back off and rebuild the session
                msg = str(e)
                if "429" not in msg and "Too Many" not in msg and "timed out" not in msg.lower():
                    print(f"\n{j.keyword} {j.win_start}: {type(e).__name__} {msg[:120]} - skipped")
                    d = None
                    break
                pbar.set_postfix_str(f"throttled, sleeping {backoff}s")
                time.sleep(backoff)
                backoff = min(backoff * 2, 1800)
                py = TrendReq(hl="en-US", tz=300, timeout=(10, 30))
        if d is not None:
            if d.empty:  # no data at all: record an explicit empty marker
                rows.append((j.keyword, j.win_start, pd.NaT, np.nan))
            else:
                for wk, v in d[j.keyword].items():
                    rows.append((j.keyword, j.win_start, wk, float(v)))
        if rows:  # save after every request: throttling can stall the run for hours
            have = _save(have, rows)
            rows = []
        time.sleep(pause + random.random())
    return _save(have, rows)


def _save(have: pd.DataFrame | None, rows: list) -> pd.DataFrame:
    new = pd.DataFrame(rows, columns=["keyword", "win_start", "gweek", "svi"])
    out = pd.concat([x for x in (have, new) if x is not None and len(x)], ignore_index=True) \
        if (have is not None or rows) else new
    out.to_parquet(CACHE, index=False)
    return out


def abnormal() -> pd.DataFrame:
    """abn_google per (keyword, trade Friday), computed within windows (no stitching)."""
    g = pd.read_parquet(CACHE).dropna(subset=["gweek"]).sort_values(["keyword", "win_start", "gweek"])
    g["lx"] = np.log1p(g["svi"])
    grp = g.groupby(["keyword", "win_start"])
    base = grp["lx"].transform(lambda s: s.shift(1).rolling(BASELINE_WEEKS, min_periods=MIN_BASELINE).median())
    base_svi = grp["svi"].transform(lambda s: s.shift(1).rolling(BASELINE_WEEKS, min_periods=MIN_BASELINE).median())
    g["abn_google"] = (g["lx"] - base).where(base_svi >= MIN_BASE_SVI)
    g["pos"] = grp.cumcount()
    g = g[g["pos"] >= 10]
    # Latest window wins for weeks covered by several windows.
    g = g.sort_values("win_start").drop_duplicates(["keyword", "gweek"], keep="last")
    g["week"] = g["gweek"] + pd.Timedelta(days=12)  # Sunday-start week -> trade Friday after it ends
    out = g[["keyword", "week", "svi", "abn_google"]].sort_values(["keyword", "week"])
    out.to_parquet(ABN, index=False)
    return out
