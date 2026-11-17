"""Project-wide paths and settings."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
MANUAL = DATA / "manual"

# Wikimedia pageview API starts on 2015-07-01; this is the start of the study sample.
SAMPLE_START = "2015-07-01"

# Wikimedia throttles clients (HTTP 429) whose User-Agent has no way to reach the operator.
# Contact comes from the WIKI_CONTACT env var, else from the git-ignored file `.wikicontact`.
_contact_file = ROOT / ".wikicontact"
_contact = os.environ.get("WIKI_CONTACT", "").strip() or (
    # utf-8-sig: PowerShell's Set-Content writes a BOM, which is invalid in an HTTP header.
    _contact_file.read_text(encoding="utf-8-sig").strip() if _contact_file.exists() else ""
)
USER_AGENT = "wikiattention-research/0.1" + (f" ({_contact})" if _contact else " (academic research project)")

for _p in (RAW, PROCESSED, MANUAL):
    _p.mkdir(parents=True, exist_ok=True)
