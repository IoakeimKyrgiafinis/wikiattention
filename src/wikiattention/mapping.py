"""Map S&P 500 tickers to English Wikipedia company articles, point in time.

Primary source: monthly historical revisions of "List of S&P 500 companies". Each revision's
constituents table (and, in older revisions, the "changes" table) links every ticker to the
company article as it was named at the time. Old tickers (FB, ANTM, ...) are therefore mapped
by the page as editors linked it then.

Link targets are then resolved to today's canonical title (following redirects/page moves), so
the unit of analysis is one current article per company. Rows in data/manual/mapping_overrides.csv
(ticker,title) take precedence over everything.
"""

from __future__ import annotations

import re
from collections import Counter
from urllib.parse import unquote

import pandas as pd
from bs4 import BeautifulSoup
from tqdm import tqdm

from .config import MANUAL, PROCESSED, RAW, SAMPLE_START
from .http import get_json

API = "https://en.wikipedia.org/w/api.php"
LIST_PAGES = {
    "sp500": "List of S&P 500 companies",
    "sp400": "List of S&P 400 companies",
    "sp600": "List of S&P 600 companies",   # page created 2018-08-27
}
INDEXES = list(LIST_PAGES)
LIST_PAGE = LIST_PAGES["sp500"]


def snapshot_file(index: str = "sp500"):
    """snap_date, revid, ticker, linked_title[, member] per harvested revision."""
    return RAW / ("list_page_links.parquet" if index == "sp500" else f"list_page_links_{index}.parquet")


SNAPSHOT_LINKS = snapshot_file("sp500")
MAPPING = PROCESSED / "ticker_page_map.parquet"
OVERRIDES = MANUAL / "mapping_overrides.csv"

TICKER_RE = re.compile(r"^[A-Z][A-Z0-9]{0,5}(?:[.\-][A-Z]{1,2})?$")
# Links in the security column that are not company articles.
_SKIP_PREFIXES = ("Ticker_symbol", "File:", "Help:", "Wikipedia:", "Template:", "Special:", "Category:")


# --------------------------------------------------------------------------------------
# 1. Harvest ticker -> linked title pairs from historical revisions of the list page
# --------------------------------------------------------------------------------------

def _revision_index(since: str, page: str | None = None) -> pd.Series:
    """All revision ids of a list page since `since`, indexed by timestamp (one paged pass)."""
    params = {"action": "query", "format": "json", "formatversion": 2, "prop": "revisions",
              "titles": page or LIST_PAGE, "rvlimit": "max", "rvdir": "newer", "rvprop": "ids|timestamp",
              "rvstart": (pd.Timestamp(since) - pd.Timedelta(days=400)).strftime("%Y-%m-%dT00:00:00Z")}
    revs = []
    while True:
        js = get_json(API, params)
        revs += js["query"]["pages"][0].get("revisions", [])
        if "continue" not in js:
            break
        params = {**params, **js["continue"]}
    s = pd.Series([r["revid"] for r in revs],
                  index=pd.to_datetime([r["timestamp"] for r in revs]).tz_localize(None))
    return s.sort_index()


def _revision_at(ts: pd.Timestamp, index: pd.Series | None = None) -> int | None:
    """ID of the latest revision of the list page strictly before `ts`."""
    index = _revision_index(str(ts)) if index is None else index
    before = index[index.index < ts]
    return int(before.iloc[-1]) if len(before) else None


def _revision_html(revid: int) -> str:
    js = get_json(API, {"action": "parse", "format": "json", "formatversion": 2,
                        "oldid": revid, "prop": "text"})
    return js["parse"]["text"]


def _title_from_href(href: str) -> str | None:
    if not href.startswith("/wiki/"):
        return None
    t = unquote(href[len("/wiki/"):]).split("#")[0]
    if not t or t.startswith(_SKIP_PREFIXES):
        return None
    return t.replace("_", " ")


def parse_ticker_links(html: str) -> list[tuple[str, str]]:
    """Find (ticker, linked article) pairs in every wikitable on the page.

    Works for both the constituents table (Symbol | Security | ...) and the changes table
    (Date | Added ticker | Added security | Removed ticker | Removed security | Reason): any cell
    whose text looks like a ticker, immediately followed by a cell containing a wiki link.
    """
    soup = BeautifulSoup(html, "lxml")
    pairs = []
    for table in soup.select("table.wikitable"):
        for tr in table.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            for a, b in zip(cells, cells[1:]):
                tick = a.get_text(" ", strip=True).replace("​", "")
                if not TICKER_RE.match(tick):
                    continue
                link = b.find("a", href=True)
                title = _title_from_href(link["href"]) if link else None
                if title:
                    pairs.append((tick, title))
    return pairs


_TICKER_HDR = re.compile(r"ticker|symbol", re.I)
_NAME_HDR = re.compile(r"company|security", re.I)


def parse_constituents(html: str) -> list[tuple[str, str | None]]:
    """(ticker, linked article) for every row of the constituents table(s).

    Located by header, since column order changes across revisions (Symbol | Security in some
    years, Company | Ticker symbol in others) and the table was sometimes split in two. Tables
    whose header mentions Added/Removed (the changes log) are skipped.
    """
    soup = BeautifulSoup(html, "lxml")
    out = []
    for table in soup.select("table.wikitable"):
        rows = table.find_all("tr")
        if not rows:
            continue
        hdr = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])]
        if any(re.search(r"added|removed", h, re.I) for h in hdr):
            continue
        tcol = next((i for i, h in enumerate(hdr) if _TICKER_HDR.search(h)), None)
        ncol = next((i for i, h in enumerate(hdr) if _NAME_HDR.search(h) and i != tcol), None)
        if tcol is None or ncol is None:
            continue
        for tr in rows[1:]:
            cells = tr.find_all(["td", "th"])
            if len(cells) <= max(tcol, ncol):
                continue
            tick = cells[tcol].get_text("", strip=True).replace("​", "").replace(" ", "").upper()
            if not TICKER_RE.match(tick):
                continue
            link = cells[ncol].find("a", href=True)
            out.append((tick, _title_from_href(link["href"]) if link else None))
    return out


def harvest_snapshots(start: str = "2015-01-01", freq: str = "MS", force: bool = False,
                      index: str = "sp500") -> pd.DataFrame:
    """Parse one revision per period (default: first of each month) since `start`.

    `member` marks rows from the constituents table (vs. the changes log); it is used to rebuild
    membership for the S&P 400/600, which have no other free point-in-time source.
    """
    path = snapshot_file(index)
    have = pd.read_parquet(path) if path.exists() and not force else None
    done = set(have["snap_date"]) if have is not None else set()

    dates = pd.date_range(start, pd.Timestamp.today().normalize(), freq=freq)
    cols = ["snap_date", "revid", "ticker", "linked_title", "member"]
    out = have if have is not None else pd.DataFrame(columns=cols)
    rows = []

    def save() -> pd.DataFrame:
        nonlocal out, rows
        out = pd.concat([out, pd.DataFrame(rows, columns=cols)]) if rows else out
        out = out.drop_duplicates().sort_values(["snap_date", "ticker"]).reset_index(drop=True)
        out.to_parquet(path, index=False)
        rows = []
        return out

    todo = [d for d in dates if d not in done]
    rindex = _revision_index(start, LIST_PAGES[index]) if todo else None
    for i, d in enumerate(tqdm(todo, desc=f"{index} list-page revisions", mininterval=5), 1):
        revid = _revision_at(d, rindex)
        if revid is not None:
            html = _revision_html(revid)
            mem = parse_constituents(html)
            rows += [(d, revid, t, title, True) for t, title in mem]
            seen = set(mem)
            rows += [(d, revid, t, title, False) for t, title in parse_ticker_links(html)
                     if (t, title) not in seen]
        if i % 10 == 0:  # checkpoint so an interrupted run can resume
            save()
    return save()


# --------------------------------------------------------------------------------------
# 2. Resolve linked titles to current canonical article titles
# --------------------------------------------------------------------------------------

def resolve_titles(titles: list[str]) -> dict[str, str | None]:
    """Map each title to its current canonical title (following redirects). None if missing."""
    out: dict[str, str | None] = {}
    titles = sorted(set(titles))
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        js = get_json(API, {"action": "query", "format": "json", "formatversion": 2,
                            "titles": "|".join(batch), "redirects": 1})
        q = js["query"]
        norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir = {r["from"]: r["to"] for r in q.get("redirects", [])}
        missing = {p["title"] for p in q["pages"] if p.get("missing") or p.get("invalid")}
        for t in batch:
            c = norm.get(t, t)
            seen = set()
            while c in redir and c not in seen:  # follow redirect chains
                seen.add(c)
                c = redir[c]
            out[t] = None if c in missing else c
    return out


# --------------------------------------------------------------------------------------
# 3. Build the final ticker-interval -> page map
# --------------------------------------------------------------------------------------

def build(force_harvest: bool = False) -> pd.DataFrame:
    """Map every membership spell (S&P 500, 400, 600) to an article, using that index's list page."""
    from .universe import ALL_INTERVALS

    intervals = pd.read_parquet(ALL_INTERVALS)
    intervals = intervals[intervals["end"].isna() | (intervals["end"] > SAMPLE_START)]
    links_by = {}
    for ix in intervals["sp_index"].unique():
        lk = harvest_snapshots(force=force_harvest, index=ix)
        links_by[ix] = lk.dropna(subset=["linked_title"]).copy()
    canon = resolve_titles(pd.concat(links_by.values())["linked_title"].unique().tolist())
    for lk in links_by.values():
        lk["page"] = lk["linked_title"].map(canon)

    overrides = load_overrides()

    rows = []
    for r in intervals.itertuples(index=False):
        links = links_by[r.sp_index]
        ov = overrides[overrides["ticker"] == r.ticker]
        if len(ov):
            # Overrides fully define the mapping for this ticker, clipped to the membership spell.
            r_end = r.end if pd.notna(r.end) else pd.Timestamp.max
            for o in ov.itertuples(index=False):
                s = max(r.start, o.start) if pd.notna(o.start) else r.start
                e = min(r_end, o.end) if pd.notna(o.end) else r_end
                if s < e:
                    rows.append((r.sp_index, r.ticker, s, e if e != pd.Timestamp.max else pd.NaT,
                                 o.title or None, "override" if o.title else "excluded", 1.0, o.note))
            continue
        lk = links[(links["ticker"] == r.ticker) & links["page"].notna()]
        # Prefer snapshots taken while the ticker was a member (±60 days slack).
        lo = r.start - pd.Timedelta(days=60)
        hi = (r.end + pd.Timedelta(days=60)) if pd.notna(r.end) else pd.Timestamp.max
        during = lk[(lk["snap_date"] >= lo) & (lk["snap_date"] <= hi)]
        pool = during if len(during) else lk
        if pool.empty:
            rows.append((r.sp_index, r.ticker, r.start, r.end, None, "unmapped", 0.0, ""))
            continue
        # Use the most recent snapshot's link: editors update links as articles split/move
        # (e.g. FB linked "Facebook" in 2016 but "Meta Platforms" by 2022). Report agreement
        # with all other snapshots so disagreements can be reviewed.
        counts = Counter(pool["page"])
        page = pool.sort_values("snap_date")["page"].iloc[-1]
        share = counts[page] / sum(counts.values())
        others = "; ".join(f"{p} ({c})" for p, c in counts.most_common() if p != page)
        rows.append((r.sp_index, r.ticker, r.start, r.end, page,
                     "list_page" if len(during) else "list_page_outside_interval", share, others))

    m = pd.DataFrame(rows, columns=["sp_index", "ticker", "start", "end", "page", "source", "agreement", "alternatives"])
    # Unlinked / red-linked rows: match by company name, verified by the ticker in the article.
    nm = match_unlinked(m).dropna(subset=["page"]).set_index(["sp_index", "ticker"])["page"]
    key = pd.MultiIndex.from_frame(m[["sp_index", "ticker"]])
    hit = (m["source"] == "unmapped") & key.isin(nm.index)
    m.loc[hit, "page"] = nm.reindex(key[hit]).values
    m.loc[hit, "source"] = "name_match"
    bad = check_pages(m["page"].dropna().unique().tolist())
    if bad:
        print("WARNING - mapped pages that are missing or disambiguation pages "
              "(add overrides):", bad)
    m.to_parquet(MAPPING, index=False)
    return m


NAME_MATCHES = RAW / "name_matches.parquet"  # sp_index, ticker, name, page (None = no match)
_SUFFIXES = ["", " Inc.", ", Inc.", " Corporation", " Company", " Holdings", " Group", " plc", " Ltd."]
_STRIP = re.compile(r"[,]?\s+(Inc\.?|Corp\.?|Corporation|Co\.|Company|Ltd\.?|plc|N\.V\.|S\.A\.|Holdings?|Group)$", re.I)


def name_variants(name: str, redlink: str | None = None) -> list[str]:
    """Candidate article titles for a company name that the list page did not link."""
    out = [redlink] if redlink else []
    base = name.strip()
    stems = [base, _STRIP.sub("", base)]
    for s in stems:
        for v in (s, s.title() if s.isupper() and len(s) > 4 else s):
            out += [v + suf for suf in _SUFFIXES]
            out.append(v + " (company)")
    return list(dict.fromkeys(t for t in out if t))


def _unlinked_names(index: str, tickers: set[str]) -> dict[str, tuple[str, str | None]]:
    """ticker -> (company name, red-link title) from the latest revision listing it."""
    s = pd.read_parquet(snapshot_file(index))
    s = s[s["ticker"].isin(tickers) & s["member"].astype(bool)]
    last = s.sort_values("snap_date").groupby("ticker")["revid"].last()
    out = {}
    for revid, ticks in tqdm(last.groupby(last).groups.items(), desc=f"{index} unlinked names"):
        soup = BeautifulSoup(_revision_html(int(revid)), "lxml")
        for table in soup.select("table.wikitable"):
            rows = table.find_all("tr")
            hdr = [c.get_text(" ", strip=True) for c in rows[0].find_all(["th", "td"])] if rows else []
            tcol = next((i for i, h in enumerate(hdr) if _TICKER_HDR.search(h)), None)
            ncol = next((i for i, h in enumerate(hdr) if _NAME_HDR.search(h) and i != tcol), None)
            if tcol is None or ncol is None or any(re.search(r"added|removed", h, re.I) for h in hdr):
                continue
            for tr in rows[1:]:
                cells = tr.find_all(["td", "th"])
                if len(cells) <= max(tcol, ncol):
                    continue
                tick = cells[tcol].get_text("", strip=True).replace("​", "").replace(" ", "").upper()
                if tick in ticks and tick not in out:
                    a = cells[ncol].find("a")
                    red = None
                    if a is not None and "redlink=1" in a.get("href", ""):
                        red = re.sub(r" \(page does not exist\)$", "", a.get("title", "")) or None
                    out[tick] = (cells[ncol].get_text(" ", strip=True), red)
    return out


def _EXCH_TICKER(ticker: str) -> re.Pattern:
    """Ticker next to an exchange name: {{NYSE|ALE}}, {{NASDAQ|XNCR}}, "Nasdaq: VIR", "NYSE: BRK.B"."""
    t = re.escape(ticker).replace(r"\.", r"[.\-]?")
    return re.compile(rf"(?:NYSE|NASDAQ|Nasdaq|nasdaq|nyse|AMEX|Amex)[^\n{{}}]{{0,30}}?[|:]\s*{t}(?![A-Za-z0-9])")


def _mentions_ticker(pages: list[str], ticker_of: dict[str, set[str]]) -> dict[str, bool]:
    """Does each article's wikitext mention one of its tickers (infobox traded_as, e.g. NYSE|ALE)?"""
    ok = {}
    for i in range(0, len(pages), 20):
        batch = pages[i : i + 20]
        js = get_json(API, {"action": "query", "format": "json", "formatversion": 2, "prop": "revisions",
                            "rvprop": "content", "rvslots": "main", "titles": "|".join(batch)})
        for p in js["query"]["pages"]:
            text = p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
            ticks = ticker_of.get(p["title"], set())
            ok[p["title"]] = any(_EXCH_TICKER(t).search(text) for t in ticks)
    return ok


def match_unlinked(m: pd.DataFrame, refresh: bool = False) -> pd.DataFrame:
    """Find articles for spells whose list-page row had no (existing) link, by company name.

    A candidate title is accepted only if it exists, is not a disambiguation page, and its wikitext
    mentions the ticker (normally in the infobox), so generic names cannot match the wrong article.
    """
    have = pd.read_parquet(NAME_MATCHES) if NAME_MATCHES.exists() and not refresh else None
    rows = []
    for ix, g in m[m["source"] == "unmapped"].groupby("sp_index"):
        todo = set(g["ticker"]) - (set(have.loc[have["sp_index"] == ix, "ticker"]) if have is not None else set())
        if not todo:
            continue
        names = _unlinked_names(ix, todo)
        cands = {t: name_variants(*names[t]) for t in names}
        canon = resolve_titles(sorted({c for cs in cands.values() for c in cs}))
        pages = sorted({p for p in canon.values() if p})
        bad = set(check_pages(pages))
        ticker_of: dict[str, set[str]] = {}
        for t, cs in cands.items():
            for c in cs:
                if canon.get(c):
                    ticker_of.setdefault(canon[c], set()).add(t)
        ment = _mentions_ticker([p for p in pages if p not in bad], ticker_of)
        for t in todo:
            name = names.get(t, ("", None))[0]
            page = next((canon[c] for c in cands.get(t, []) if canon.get(c) and canon[c] not in bad
                         and ment.get(canon[c]) and t in ticker_of.get(canon[c], set())), None)
            rows.append((ix, t, name, page))
    new = pd.DataFrame(rows, columns=["sp_index", "ticker", "name", "page"])
    out = pd.concat([x for x in (have, new) if x is not None and len(x)], ignore_index=True) \
        if (have is not None or len(new)) else new
    out.to_parquet(NAME_MATCHES, index=False)
    return out


def load_overrides() -> pd.DataFrame:
    """Manual mapping rows: ticker,start,end,title,note. Blank start/end = open; blank title = exclude."""
    cols = ["ticker", "start", "end", "title", "note"]
    if not OVERRIDES.exists():
        return pd.DataFrame(columns=cols)
    ov = pd.read_csv(OVERRIDES, comment="#", dtype=str, keep_default_na=False)
    ov["start"] = pd.to_datetime(ov["start"].replace("", None))
    ov["end"] = pd.to_datetime(ov["end"].replace("", None))
    return ov[cols]


def check_pages(pages: list[str]) -> list[str]:
    """Return pages that do not exist or are disambiguation pages."""
    bad = []
    for i in range(0, len(pages), 50):
        batch = pages[i : i + 50]
        js = get_json(API, {"action": "query", "format": "json", "formatversion": 2,
                            "prop": "pageprops", "ppprop": "disambiguation", "titles": "|".join(batch)})
        for p in js["query"]["pages"]:
            if p.get("missing") or p.get("invalid") or "pageprops" in p:
                bad.append(p["title"])
    return bad
