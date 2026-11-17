"""Daily prices and volume from Yahoo Finance (yfinance).

Yahoo only keeps histories under *current* symbols, and old symbols get reused by unrelated
securities (e.g. "FB" is a different instrument since 2025; Meta's full history is under "META").
So for each S&P 500 membership spell we try, in order:
  1. the spell's own ticker,
  2. other tickers mapped to the same Wikipedia article (renames: FB -> META, ANTM -> ELV, ...),
and accept the first whose data covers >= `min_coverage` of the spell's trading days.
Spells with no adequate history (mostly acquired/delisted firms) are reported as missing.
"""

from __future__ import annotations

import logging

import pandas as pd
import yfinance as yf
from tqdm import tqdm

from .config import PROCESSED, RAW
from .mapping import MAPPING

PRICES = RAW / "prices.parquet"                  # symbol, date, open, high, low, close, adj_close, volume
SPELL_SYMBOLS = PROCESSED / "spell_symbols.parquet"  # ticker, start, end, page, symbol, coverage
START = "2015-01-01"
BENCHMARKS = ["SPY"]

logging.getLogger("yfinance").setLevel(logging.CRITICAL)  # delisted symbols are expected


def yahoo_symbol(ticker: str) -> str:
    return ticker.replace(".", "-")


def download(symbols: list[str], start: str = START, chunk: int = 100) -> pd.DataFrame:
    frames = []
    for i in tqdm(range(0, len(symbols), chunk), desc="yahoo chunks"):
        batch = symbols[i : i + chunk]
        d = yf.download(batch, start=start, auto_adjust=False, actions=False, progress=False,
                        group_by="ticker", threads=True)
        if d.empty:
            continue
        long = (d.stack(level=0, future_stack=True).rename_axis(["date", "symbol"]).reset_index()
                  .rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close",
                                   "Adj Close": "adj_close", "Volume": "volume"}))
        frames.append(long.dropna(subset=["close"]))
    cols = ["symbol", "date", "open", "high", "low", "close", "adj_close", "volume"]
    if not frames:
        return pd.DataFrame(columns=cols)
    out = pd.concat(frames, ignore_index=True)
    return out[cols].sort_values(["symbol", "date"]).reset_index(drop=True)


SHARES = RAW / "shares.parquet"  # symbol, shares (current shares outstanding)


def fetch_shares(symbols: list[str] | None = None, workers: int = 8) -> pd.DataFrame:
    """Current shares outstanding per symbol.

    Yahoo's historical share series mixes pre- and post-split counts, so size is approximated as
    split-adjusted close x *current* shares (ignores buybacks/issuance since; fine for log size and
    value weights, not for precise market caps).
    """
    from concurrent.futures import ThreadPoolExecutor

    have = pd.read_parquet(SHARES) if SHARES.exists() else None
    if symbols is None:
        symbols = sorted(pd.read_parquet(PRICES)["symbol"].unique())
        if have is not None:  # incremental: only symbols not fetched yet
            symbols = sorted(set(symbols) - set(have["symbol"]))

    def one(s: str) -> tuple[str, float]:
        try:
            return s, float(yf.Ticker(s).fast_info["shares"])
        except Exception:
            return s, float("nan")

    with ThreadPoolExecutor(workers) as ex:
        rows = list(tqdm(ex.map(one, symbols), total=len(symbols), desc="shares"))
    df = pd.DataFrame(rows, columns=["symbol", "shares"])
    if have is not None:
        df = pd.concat([have[~have["symbol"].isin(df["symbol"])], df], ignore_index=True)
    df.to_parquet(SHARES, index=False)
    return df


def daily_returns(px: pd.DataFrame | None = None, max_gap: float = 0.02) -> pd.DataFrame:
    """Clean daily total returns per symbol.

    - Rows with zero volume are dropped (Yahoo back-fills pre-listing/stale days with volume 0).
    - Returns come from `adj_close` (dividends + splits), but Yahoo's adjustment factors are
      sometimes wrong around spin-offs (e.g. DHR 2016-07-05: adj +61% vs close +3.6%). When the
      adjusted and unadjusted returns differ by more than `max_gap`, the unadjusted return is used.
    """
    px = pd.read_parquet(PRICES) if px is None else px
    px = px[px["volume"] > 0].sort_values(["symbol", "date"]).copy()
    g = px.groupby("symbol")
    r_adj = g["adj_close"].pct_change()
    r_cls = g["close"].pct_change()
    bad = (r_adj - r_cls).abs() > max_gap
    px["ret"] = r_adj.where(~bad, r_cls)
    px["adj_fixed"] = bad
    return px.dropna(subset=["ret"])


def build(min_coverage: float = 0.9, refresh: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    spells = pd.read_parquet(MAPPING)
    spells = spells[spells["page"].notna()].copy()

    # Candidate symbols per spell: own ticker, then same-article tickers (latest spell first).
    latest = spells.sort_values("start", ascending=False)
    by_page = latest.groupby("page")["ticker"].apply(lambda s: list(dict.fromkeys(s)))
    spells["candidates"] = [
        [yahoo_symbol(t)] + [yahoo_symbol(x) for x in by_page[p] if x != t]
        for t, p in zip(spells["ticker"], spells["page"])
    ]
    symbols = sorted({s for c in spells["candidates"] for s in c} | set(BENCHMARKS))

    px = download(symbols) if refresh or not PRICES.exists() else pd.read_parquet(PRICES)
    # Yahoo batches fail silently for some symbols; retry empties in smaller batches.
    for chunk in (100, 10, 1):
        missing = sorted(set(symbols) - set(px["symbol"]))
        if not missing:
            break
        got = download(missing, chunk=chunk)
        if len(got):
            px = pd.concat([px, got], ignore_index=True)
    px = px.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
    px.to_parquet(PRICES, index=False)

    # Trading calendar from the benchmark; coverage = share of calendar days in spell with data.
    cal = pd.DatetimeIndex(sorted(px.loc[px["symbol"] == "SPY", "date"].unique()))
    dates_by_sym = px.groupby("symbol")["date"].apply(pd.DatetimeIndex)

    def coverage(sym: str, s: pd.Timestamp, e: pd.Timestamp) -> float:
        days = cal[(cal >= s) & (cal < e)]
        if len(days) == 0 or sym not in dates_by_sym.index:
            return 0.0
        return len(days.intersection(dates_by_sym[sym])) / len(days)

    rows = []
    for r in spells.itertuples(index=False):
        s = max(r.start, pd.Timestamp(START))
        e = r.end if pd.notna(r.end) else cal.max() + pd.Timedelta(days=1)
        best = (None, 0.0)
        for sym in r.candidates:
            c = coverage(sym, s, e)
            if c >= min_coverage:
                best = (sym, c)
                break
            best = max(best, (sym, c), key=lambda x: x[1])
        sym, c = best
        rows.append((r.sp_index, r.ticker, r.start, r.end, r.page, sym if c >= min_coverage else None, c))

    ss = pd.DataFrame(rows, columns=["sp_index", "ticker", "start", "end", "page", "symbol", "coverage"])
    ss.to_parquet(SPELL_SYMBOLS, index=False)
    return px, ss
