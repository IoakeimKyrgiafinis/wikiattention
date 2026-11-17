"""Daily Wikipedia pageviews per company article, including views arriving via redirects.

The pageviews API attributes a view to the title that was requested. Someone opening
"Facebook, Inc." after the page moved to "Meta Platforms" is counted under the redirect title,
and before the move all views were under the old title. Summing the canonical title and all of
its redirects therefore gives a continuous series across renames.

Per-title series are stored (not just the sums) so suspicious redirects (e.g. a redirect that
used to be a separate article) can be audited and excluded later.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote

import pandas as pd
import requests
from tqdm import tqdm

from .config import PROCESSED, RAW, SAMPLE_START
from .http import get_json, session
from .mapping import API, MAPPING

PV_API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
REDIRECTS = RAW / "redirects.parquet"          # page, title (title == page for the article itself)
TITLE_VIEWS = RAW / "title_views.parquet"      # title, date, views
PAGE_VIEWS = PROCESSED / "page_views.parquet"  # page, date, views (sum over page + redirects)


def fetch_redirects(pages: list[str]) -> pd.DataFrame:
    """All main-namespace redirects pointing to each page (includes former titles after moves)."""
    rows = [(p, p) for p in pages]
    for i in range(0, len(pages), 50):
        batch = pages[i : i + 50]
        params = {"action": "query", "format": "json", "formatversion": 2, "prop": "redirects",
                  "titles": "|".join(batch), "rdnamespace": 0, "rdlimit": "max", "rdprop": "title"}
        while True:
            js = get_json(API, params)
            for p in js["query"]["pages"]:
                for r in p.get("redirects", []):
                    rows.append((p["title"], r["title"]))
            if "continue" not in js:
                break
            params = {**params, **js["continue"]}
    df = pd.DataFrame(rows, columns=["page", "title"]).drop_duplicates()
    df.to_parquet(REDIRECTS, index=False)
    return df


def fetch_title(title: str, start: str, end: str, agent: str = "user") -> pd.DataFrame:
    """Daily views for one exact title. Returns an empty frame when the API has no data."""
    url = (f"{PV_API}/en.wikipedia/all-access/{agent}/"
           f"{quote(title.replace(' ', '_'), safe='')}/daily/"
           f"{pd.Timestamp(start):%Y%m%d}00/{pd.Timestamp(end):%Y%m%d}00")
    r = session().get(url, timeout=60)
    if r.status_code == 404:  # no views recorded for this title in the range
        return pd.DataFrame(columns=["title", "date", "views"])
    r.raise_for_status()
    items = r.json().get("items", [])
    return pd.DataFrame({
        "title": title,
        "date": pd.to_datetime([it["timestamp"][:8] for it in items], format="%Y%m%d"),
        "views": [it["views"] for it in items],
    })


def fetch_all(start: str = SAMPLE_START, end: str | None = None, workers: int = 6,
              refresh: bool = False, checkpoint: int = 2000) -> pd.DataFrame:
    """Fetch views for every mapped page and its redirects; aggregate to page level.

    Incremental: titles already in TITLE_VIEWS are only fetched from their last stored date.
    Results are saved every `checkpoint` titles, so an interrupted run (lost connection, Ctrl-C)
    only refetches the titles since the last save.
    """
    end = end or (pd.Timestamp.today().normalize() - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    pages = sorted(pd.read_parquet(MAPPING)["page"].dropna().unique())
    redirects = fetch_redirects(pages) if refresh or not REDIRECTS.exists() else pd.read_parquet(REDIRECTS)
    missing_pages = set(pages) - set(redirects["page"])
    if missing_pages:
        redirects = fetch_redirects(pages)

    have = pd.read_parquet(TITLE_VIEWS) if TITLE_VIEWS.exists() else None
    last = have.groupby("title")["date"].max() if have is not None else pd.Series(dtype="datetime64[ns]")

    jobs = {}
    for t in redirects["title"].unique():
        s = last.get(t)
        s = (s + pd.Timedelta(days=1)) if s is not None and not pd.isna(s) else pd.Timestamp(start)
        if s <= pd.Timestamp(end):
            jobs[t] = s

    def save(have: pd.DataFrame | None, frames: list) -> pd.DataFrame | None:
        new = pd.concat([f for f in frames if len(f)], ignore_index=True) if frames else None
        parts = [x for x in (have, new) if x is not None]
        if not parts:
            return have
        tv = pd.concat(parts, ignore_index=True)
        tv = tv.drop_duplicates(["title", "date"], keep="last").sort_values(["title", "date"])
        tv["views"] = tv["views"].astype("int64")
        tv.to_parquet(TITLE_VIEWS, index=False)
        return tv

    frames, failed = [], []
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fetch_title, t, s, end): t for t, s in jobs.items()}
        for i, f in enumerate(tqdm(as_completed(futs), total=len(futs), desc="pageviews"), 1):
            try:
                frames.append(f.result())
            except requests.RequestException as e:
                failed.append((futs[f], str(e)))
            if i % checkpoint == 0:
                have, frames = save(have, frames), []
    tv = save(have, frames)
    if failed:
        print(f"{len(failed)} titles failed, e.g. {failed[:3]} - rerun to retry")

    pv = aggregate(tv, redirects)
    return pv


def audit_redirects(min_share: float = 0.2) -> pd.DataFrame:
    """Redirects contributing a large share of a page's total views.

    Expected: former titles after a page move (most views before the move date, ~0 after).
    Suspicious: a redirect with heavy traffic that overlaps the main title's traffic in time,
    which can mean it used to be a separate article (e.g. a merged subsidiary).
    """
    tv = pd.read_parquet(TITLE_VIEWS).merge(pd.read_parquet(REDIRECTS), on="title")
    tot = tv.groupby("page")["views"].sum()
    by = tv.groupby(["page", "title"]).agg(views=("views", "sum"), first=("date", "min"),
                                           last=("date", "max")).reset_index()
    by["share"] = by["views"] / by["page"].map(tot)
    main_first = by[by["title"] == by["page"]].set_index("page")["first"]
    by["main_first"] = by["page"].map(main_first)
    sus = by[(by["title"] != by["page"]) & (by["share"] >= min_share)]
    return sus.sort_values("share", ascending=False)


def aggregate(tv: pd.DataFrame | None = None, redirects: pd.DataFrame | None = None) -> pd.DataFrame:
    tv = pd.read_parquet(TITLE_VIEWS) if tv is None else tv
    redirects = pd.read_parquet(REDIRECTS) if redirects is None else redirects
    pv = (tv.merge(redirects, on="title")
            .groupby(["page", "date"], as_index=False)["views"].sum())
    # Fill days with no recorded views as 0 within each page's range.
    full = (pv.set_index(["page", "date"])["views"]
              .unstack("page").asfreq("D").fillna(0).astype("int64")
              .stack().rename("views").reset_index())
    full = full[["page", "date", "views"]].sort_values(["page", "date"])
    full.to_parquet(PAGE_VIEWS, index=False)
    return full
