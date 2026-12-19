"""Company news events from SEC EDGAR 8-K filings (free, official).

An 8-K is filed within four business days of a material event: earnings releases (item 2.02),
M&A (1.01, 2.01), executive changes (5.02), guidance or other disclosures (7.01, 8.01), etc. Counting
8-Ks in the same Fri..Thu window as the attention measures tells us whether an attention spike came
with company news. That lets us split attention into news-driven and no-news attention.

Source: data.sec.gov/submissions/CIK##########.json (one request per company: all filings with
form, filing date, acceptance time and 8-K item codes). Tickers map to CIKs via SEC's
company_tickers.json, which only lists *current* tickers, so we look up each spell's Yahoo symbol
(also current). Firms that no longer exist are mostly missing from prices too.

SEC requires a User-Agent that identifies the requester, including contact details. The contact
is read from the SEC_CONTACT env var or a git-ignored `.seccontact` file (never hard-coded).
SEC allows at most 10 requests per second.
"""

from __future__ import annotations

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from tqdm import tqdm

from .config import PROCESSED, RAW, ROOT

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS = "https://data.sec.gov/submissions/{}"
FILINGS = RAW / "edgar_8k.parquet"          # symbol, cik, accepted, date, form, items
WEEKLY = PROCESSED / "edgar_weekly.parquet"  # symbol, week, n_8k, earn_8k, other_8k
EARNINGS_ITEM = "2.02"
START = "2014-01-01"


def _contact() -> str:
    """SEC_CONTACT env var, else `.seccontact`, else the Wikimedia contact in `.wikicontact`."""
    c = os.environ.get("SEC_CONTACT", "").strip()
    for name in (".seccontact", ".wikicontact"):
        f = ROOT / name
        if not c and f.exists():
            c = f.read_text(encoding="utf-8-sig").strip()
    if not c:
        raise RuntimeError("SEC requires contact details in the User-Agent: put an email in a "
                           "git-ignored `.seccontact` file in the project root (or set SEC_CONTACT).")
    return c


_lock = threading.Lock()
_last = [0.0]


def _get(url: str, s: requests.Session) -> requests.Response:
    """GET with a global pace of <= 8 requests/second and retries on 429/5xx."""
    for attempt in range(6):
        with _lock:
            wait = _last[0] + 0.125 - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.monotonic()
        r = s.get(url, timeout=60)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        return r
    r.raise_for_status()
    return r


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = f"wikiattention-research {_contact()}"
    s.headers["Accept-Encoding"] = "gzip, deflate"
    return s


def ticker_ciks(s: requests.Session) -> dict[str, int]:
    js = _get(TICKERS_URL, s).json()
    return {v["ticker"].upper(): int(v["cik_str"]) for v in js.values()}


def _filings_frame(block: dict) -> pd.DataFrame:
    cols = ["form", "filingDate", "acceptanceDateTime", "items"]
    return pd.DataFrame({c: block.get(c, []) for c in cols})


def fetch_company(cik: int, s: requests.Session) -> pd.DataFrame:
    """All 8-K filings of one company since START (recent block + older paged files)."""
    r = _get(SUBMISSIONS.format(f"CIK{cik:010d}.json"), s)
    if r.status_code == 404:
        return pd.DataFrame()
    r.raise_for_status()
    js = r.json()
    frames = [_filings_frame(js["filings"]["recent"])]
    for f in js["filings"].get("files", []):
        if f.get("filingTo", "9999") >= START:
            rr = _get(SUBMISSIONS.format(f["name"]), s)
            if rr.ok:
                frames.append(_filings_frame(rr.json()))
    d = pd.concat(frames, ignore_index=True)
    d = d[d["form"].isin(["8-K", "8-K/A"]) & (d["filingDate"] >= START)]
    return d.assign(cik=cik)


def fetch(workers: int = 4, refresh: bool = False) -> pd.DataFrame:
    from .prices import SPELL_SYMBOLS

    ss = pd.read_parquet(SPELL_SYMBOLS).dropna(subset=["symbol"])
    symbols = sorted(ss["symbol"].unique())
    have = pd.read_parquet(FILINGS) if FILINGS.exists() and not refresh else None
    done = set(have["symbol"]) if have is not None else set()

    s = _session()
    tc = ticker_ciks(s)
    sym_cik = {}
    for sym in symbols:
        cik = tc.get(sym.upper()) or tc.get(sym.upper().replace("-", "."))
        if cik:
            sym_cik[sym] = cik
    todo = [x for x in sym_cik if x not in done]

    local = threading.local()

    def one(sym: str) -> pd.DataFrame:
        if not hasattr(local, "s"):
            local.s = _session()
        try:
            return fetch_company(sym_cik[sym], local.s).assign(symbol=sym)
        except Exception as e:  # keep going; reruns retry missing symbols
            print(f"\n{sym}: {type(e).__name__} {str(e)[:100]}")
            return None

    frames = []
    with ThreadPoolExecutor(workers) as ex:
        for f in tqdm(ex.map(one, todo), total=len(todo), desc="edgar 8-K", mininterval=10):
            if f is not None and len(f):
                frames.append(f)
    new = pd.concat(frames, ignore_index=True) if frames else None
    out = pd.concat([x for x in (have, new) if x is not None], ignore_index=True)
    out.to_parquet(FILINGS, index=False)
    missing = set(symbols) - set(sym_cik)
    print(f"edgar: {len(sym_cik)}/{len(symbols)} symbols matched to a CIK "
          f"({len(missing)} unmatched, mostly delisted)")
    return out


def available_date(accepted: pd.Series) -> pd.Series:
    """Calendar date (New York) from which a filing is public.

    EDGAR acceptance times in the submissions API are UTC: earnings 8-Ks cluster at 20:00 UTC in
    summer and 21:00 UTC in winter, i.e. 16:00 New York time in both. Times are converted to
    America/New_York (handling daylight saving) and filings accepted at or after 16:00 New York
    time count from the next calendar day. Since the window ends Thursday and the trade is at
    Friday's close, this moves after-hours Thursday filings into the next week, which is
    conservative.
    """
    t = pd.to_datetime(accepted.str[:19], errors="coerce").dt.tz_localize("UTC")
    t = t.dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = t.dt.normalize()
    return d + pd.to_timedelta((t.dt.hour >= 16).astype(int), unit="D")


def weekly() -> pd.DataFrame:
    """8-K counts per symbol and attention week (the Fri..Thu window before trade Friday)."""
    from .panel import attention_week

    f = pd.read_parquet(FILINGS)
    f = f[f["form"] == "8-K"].copy()
    f["date"] = available_date(f["acceptanceDateTime"]).fillna(pd.to_datetime(f["filingDate"]))
    f["earn"] = f["items"].fillna("").str.contains(EARNINGS_ITEM, regex=False)
    f["week"] = attention_week(f["date"])
    w = (f.groupby(["symbol", "week"])
           .agg(n_8k=("form", "size"), earn_8k=("earn", "sum"))
           .reset_index())
    w["other_8k"] = w["n_8k"] - w["earn_8k"]
    w.to_parquet(WEEKLY, index=False)
    return w
