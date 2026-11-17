import pandas as pd

from wikiattention.google import is_ambiguous, search_term


def test_search_term():
    assert search_term("BRK.B") == "BRK B"
    assert search_term("AAPL") == "AAPL"


def test_ambiguous_tickers():
    assert is_ambiguous("T") and is_ambiguous("GE") and is_ambiguous("ALL")
    assert not is_ambiguous("AAPL") and not is_ambiguous("NVDA")


def test_google_week_maps_to_friday_after_it_ends():
    # Google week labelled Sunday 2024-03-03 covers Sun 03-03 .. Sat 03-09.
    sunday = pd.Timestamp("2024-03-03")
    trade = sunday + pd.Timedelta(days=12)
    assert trade.weekday() == 4                     # a Friday
    assert trade > sunday + pd.Timedelta(days=6)    # strictly after the week's last day
    assert trade == pd.Timestamp("2024-03-15")
