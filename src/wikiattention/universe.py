"""Point-in-time S&P 500 membership.

Source: github.com/fja05680/sp500 ("S&P 500 Historical Components & Changes (Updated).csv"),
one row per change date with the full comma-separated ticker list valid from that date.
Tickers are as of that date (e.g. FB before 2022, META after).
"""

from __future__ import annotations

import io

import pandas as pd

from .config import PROCESSED, RAW
from .http import session

SOURCE_URL = (
    "https://raw.githubusercontent.com/fja05680/sp500/master/"
    "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv"
)
RAW_FILE = RAW / "sp500_history.csv"
SNAPSHOTS = PROCESSED / "sp500_snapshots.parquet"  # date, ticker (one row per change date x member)
INTERVALS = PROCESSED / "sp500_intervals.parquet"  # ticker, start, end (end exclusive, NaT = still in)


def download(force: bool = False) -> pd.DataFrame:
    if force or not RAW_FILE.exists():
        r = session().get(SOURCE_URL, timeout=120)
        r.raise_for_status()
        RAW_FILE.write_bytes(r.content)
    return pd.read_csv(RAW_FILE, parse_dates=["date"])


def build(start: str = "2015-01-01", force: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = download(force).sort_values("date").reset_index(drop=True)

    # Keep the last snapshot before `start` so membership on `start` is defined.
    first = raw.index[raw["date"] <= start].max()
    raw = raw.loc[first if pd.notna(first) else 0 :]

    snaps = (
        raw.assign(ticker=raw["tickers"].str.split(","))
        .explode("ticker")
        .assign(ticker=lambda d: d["ticker"].str.strip())
        .loc[lambda d: d["ticker"] != "", ["date", "ticker"]]
        .reset_index(drop=True)
    )

    # Collapse snapshots into membership intervals per ticker.
    dates = list(raw["date"])
    members = [set(t.split(",")) for t in raw["tickers"]]
    rows, open_ = [], {}
    for i, (d, m) in enumerate(zip(dates, members)):
        for t in m - open_.keys():
            open_[t] = d
        for t in [t for t in open_ if t not in m]:
            rows.append((t, open_.pop(t), d))
    rows += [(t, s, pd.NaT) for t, s in open_.items()]
    intervals = pd.DataFrame(rows, columns=["ticker", "start", "end"]).sort_values(["ticker", "start"])
    intervals["start"] = intervals["start"].clip(lower=pd.Timestamp(start))

    snaps.to_parquet(SNAPSHOTS, index=False)
    intervals.to_parquet(INTERVALS, index=False)
    return snaps, intervals


ALL_INTERVALS = PROCESSED / "index_intervals.parquet"  # sp_index, ticker, start, end
EXPECTED_SIZE = {"sp400": 400, "sp600": 600}


def intervals_from_snapshots(snaps: pd.DataFrame, expected: int, min_share: float = 0.9,
                             max_share: float = 1.1, max_gap: int = 1) -> pd.DataFrame:
    """Membership spells from monthly constituent lists (snap_date, ticker).

    A ticker is a member from the first snapshot listing it until the first snapshot that does not.
    Snapshots listing fewer than `min_share` x `expected` tickers (half-edited or vandalised
    revisions) or more than `max_share` x `expected` (unpruned lists: the S&P 600 page listed ~990
    companies until 2021-02) are dropped, and absences of up to `max_gap` snapshots are bridged, since real index
    changes are rarely reversed within a month. Precision is one month: a change made during month
    m is seen at the snapshot of month m+1 (and only once Wikipedia editors recorded it).
    """
    counts = snaps.groupby("snap_date")["ticker"].nunique()
    good = counts[(counts >= min_share * expected) & (counts <= max_share * expected)].index
    dates = sorted(good)
    members = {d: set(snaps.loc[snaps["snap_date"] == d, "ticker"]) for d in dates}
    rows = []
    for t in sorted(set().union(*members.values())):
        present = [t in members[d] for d in dates]
        i = 0
        while i < len(dates):
            if not present[i]:
                i += 1
                continue
            j = i
            while True:  # extend to the next presence if at most `max_gap` snapshots are missing
                k = j + 1
                while k < len(dates) and not present[k]:
                    k += 1
                if k < len(dates) and k - j - 1 <= max_gap:
                    j = k
                else:
                    break
            end = dates[j + 1] if j + 1 < len(dates) else pd.NaT
            rows.append((t, dates[i], end))
            i = j + 1
    return pd.DataFrame(rows, columns=["ticker", "start", "end"])


def build_all(force: bool = False) -> pd.DataFrame:
    """S&P 500 spells (fja05680) plus S&P 400/600 spells from Wikipedia list-page snapshots."""
    from .mapping import harvest_snapshots

    _, iv = build(force=force)
    frames = [iv.assign(sp_index="sp500")]
    for ix, n in EXPECTED_SIZE.items():
        s = harvest_snapshots(index=ix, force=force)
        s = s[s["member"].astype(bool)]
        frames.append(intervals_from_snapshots(s, n).assign(sp_index=ix))
    out = pd.concat(frames, ignore_index=True)[["sp_index", "ticker", "start", "end"]]
    out.to_parquet(ALL_INTERVALS, index=False)
    return out


def members_on(date: str | pd.Timestamp) -> set[str]:
    iv = pd.read_parquet(INTERVALS)
    d = pd.Timestamp(date)
    m = (iv["start"] <= d) & (iv["end"].isna() | (iv["end"] > d))
    return set(iv.loc[m, "ticker"])
