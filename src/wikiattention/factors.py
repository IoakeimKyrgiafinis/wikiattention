"""Daily Fama-French factors from Ken French's data library (returns in decimals).

Fama-French 5 factors (Mkt-RF, SMB, HML, RMW, CMA, RF), momentum (Mom) and short-term reversal (ST_Rev).
"""

from __future__ import annotations

import io
import zipfile

import pandas as pd

from .config import PROCESSED
from .http import session

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = {
    "ff5": "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip",
    "mom": "F-F_Momentum_Factor_daily_CSV.zip",
    "strev": "F-F_ST_Reversal_Factor_daily_CSV.zip",
}
FACTORS = PROCESSED / "ff_factors_daily.parquet"


def _read(name: str) -> pd.DataFrame:
    r = session().get(BASE + name, timeout=120)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    text = z.read(z.namelist()[0]).decode("latin-1")
    lines = text.splitlines()
    # Header row is the first line that starts with a comma (blank date column name).
    h = next(i for i, l in enumerate(lines) if l.startswith(","))
    body = []
    for l in lines[h + 1 :]:
        if not l[:8].strip().isdigit():
            break  # end of the daily table (annual tables or copyright follow)
        body.append(l)
    df = pd.read_csv(io.StringIO("\n".join([lines[h]] + body)))
    df = df.rename(columns={df.columns[0]: "date"})
    df.columns = [c.strip() for c in df.columns]
    df["date"] = pd.to_datetime(df["date"].astype(str).str.strip(), format="%Y%m%d")
    return df.set_index("date") / 100.0


def build() -> pd.DataFrame:
    f = pd.concat([_read(v) for v in FILES.values()], axis=1, join="inner")
    f = f.rename(columns={"Mkt-RF": "MKT_RF", "Mom": "MOM", "ST_Rev": "STREV"})
    f = f.loc["2014-01-01":]
    f.reset_index().to_parquet(FACTORS, index=False)
    return f
