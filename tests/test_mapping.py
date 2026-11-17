from wikiattention.mapping import _EXCH_TICKER, name_variants, parse_constituents, parse_ticker_links

CONSTITUENTS = """
<table class="wikitable sortable"><tbody>
<tr><th>Symbol</th><th>Security</th><th>GICS Sector</th></tr>
<tr><td><a class="external text" href="https://www.nyse.com/quote/XNYS:MMM">MMM</a></td>
    <td><a href="/wiki/3M" title="3M">3M</a></td><td>Industrials</td></tr>
<tr><td>BRK.B</td><td><a href="/wiki/Berkshire_Hathaway">Berkshire Hathaway</a></td><td>Financials</td></tr>
<tr><td>T</td><td><a href="/wiki/AT%26T">AT&amp;T</a></td><td>Communication Services</td></tr>
</tbody></table>
"""

CHANGES = """
<table class="wikitable"><tbody>
<tr><th>Date</th><th>Added ticker</th><th>Added security</th><th>Removed ticker</th><th>Removed security</th><th>Reason</th></tr>
<tr><td>June 9, 2022</td><td>META</td><td><a href="/wiki/Meta_Platforms">Meta Platforms</a></td>
    <td>FB</td><td><a href="/wiki/Facebook,_Inc.">Facebook, Inc.</a></td><td>Ticker change</td></tr>
</tbody></table>
"""


def test_constituents_table():
    assert parse_ticker_links(CONSTITUENTS) == [
        ("MMM", "3M"), ("BRK.B", "Berkshire Hathaway"), ("T", "AT&T"),
    ]


def test_changes_table_both_sides():
    assert parse_ticker_links(CHANGES) == [("META", "Meta Platforms"), ("FB", "Facebook, Inc.")]


COMPANY_FIRST = """
<table class="wikitable sortable"><tbody>
<tr><th>Company</th><th>Ticker symbol</th><th>GICS Sector</th></tr>
<tr><td><a href="/wiki/Aaron%27s,_Inc.">Aaron's Inc.</a></td><td>AAN</td><td>Consumer</td></tr>
<tr><td>Unlinked Corp</td><td>UNL</td><td>Industrials</td></tr>
</tbody></table>
"""


def test_constituents_either_column_order_and_skip_changes_log():
    assert parse_constituents(CONSTITUENTS) == [
        ("MMM", "3M"), ("BRK.B", "Berkshire Hathaway"), ("T", "AT&T"),
    ]
    assert parse_constituents(COMPANY_FIRST) == [("AAN", "Aaron's, Inc."), ("UNL", None)]
    assert parse_constituents(CHANGES) == []


def test_name_variants_and_exchange_ticker():
    v = name_variants("ALLETE", "ALLETE")
    assert "Allete" in v and "ALLETE, Inc." in v and v[0] == "ALLETE"
    assert "Getty Realty" in name_variants("Getty Realty Corp.")
    assert _EXCH_TICKER("ALE").search("| traded_as = {{NYSE|ALE}}")
    assert _EXCH_TICKER("BRK.B").search("{{NYSE|BRK.B}}")
    assert not _EXCH_TICKER("ALE").search("{{NYSE|ALEX}}")
    assert not _EXCH_TICKER("LPG").search("liquefied LPG carriers")


def test_ignores_non_wikitables_and_non_ticker_cells():
    html = '<table><tr><td>XYZ</td><td><a href="/wiki/Foo">Foo</a></td></tr></table>'
    assert parse_ticker_links(html) == []
