import pandas as pd

from wikiattention.universe import intervals_from_snapshots


def _snaps(lists):
    dates = pd.date_range("2020-01-01", periods=len(lists), freq="MS")
    return pd.DataFrame([(d, t) for d, ts in zip(dates, lists) for t in ts],
                        columns=["snap_date", "ticker"]), dates


def test_spells_and_gap_bridging():
    base = ["A", "B", "C", "D"]
    s, d = _snaps([base, base + ["X"], base, base + ["X"], base, base, base + ["Y"]])
    iv = intervals_from_snapshots(s, expected=4, max_share=2, max_gap=1).set_index("ticker")
    # X: present at 1 and 3, one-month gap bridged -> one spell [1, 4)
    assert iv.loc["X", "start"] == d[1] and iv.loc["X", "end"] == d[4]
    # Y: still a member at the last snapshot
    assert iv.loc["Y", "start"] == d[6] and pd.isna(iv.loc["Y", "end"])
    assert pd.isna(iv.loc["A", "end"])


def test_broken_snapshot_ignored():
    base = ["A", "B", "C", "D", "E"]
    s, d = _snaps([base, ["A"], base])  # half-deleted revision in the middle
    iv = intervals_from_snapshots(s, expected=5)
    assert len(iv) == 5 and iv["end"].isna().all()
    s, d = _snaps([base + list("VWXYZ"), base])  # unpruned list: twice the expected size
    iv = intervals_from_snapshots(s, expected=5)
    assert set(iv["ticker"]) == set(base) and (iv["start"] == d[1]).all()


def test_long_absence_splits_spell():
    base = ["A", "B", "C", "D"]
    s, d = _snaps([base + ["X"], base, base, base + ["X"]])
    iv = intervals_from_snapshots(s, expected=4, max_share=2, max_gap=1)
    x = iv[iv["ticker"] == "X"].sort_values("start")
    assert list(x["start"]) == [d[0], d[3]]
    assert x["end"].iloc[0] == d[1]
