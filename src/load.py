"""Read Cricsheet's IPL ball-by-ball data (CSV2 format) into two tables.

Source: https://cricsheet.org/downloads/ (ipl_male_csv2.zip), licensed ODC-BY 1.0.
Each match has <id>.csv (one row per ball) and <id>_info.csv (teams, toss, result...).
Usage:  python -m src.load      -> data/processed/balls.parquet, matches.parquet
"""

import csv
import io
import re
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://cricsheet.org/downloads/ipl_male_csv2.zip"
ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
MATCH_FILE = re.compile(r"^(\d+)(_info)?\.csv$")


def parse_info(text: str) -> dict:
    info = {"teams": []}
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 3 or row[0] != "info":
            continue
        key, value = row[1], row[2]
        if key == "team":
            info["teams"].append(value)
        elif key not in ("player", "players", "registry"):
            info.setdefault(key, value)            # first value wins (e.g. first date of a match)
    return info


def match_row(match_id: str, info: dict) -> dict:
    t = info["teams"] + [None, None]
    return {
        "match_id": match_id, "date": pd.to_datetime(info.get("date", "").replace("/", "-"), errors="coerce"),
        "venue": info.get("venue"), "city": info.get("city"), "team1": t[0], "team2": t[1],
        "toss_winner": info.get("toss_winner"), "toss_decision": info.get("toss_decision"),
        "winner": info.get("winner"), "outcome": info.get("outcome"),   # "tie" / "no result" when no winner
        "method": info.get("method"),                                  # e.g. D/L
        "win_by_runs": pd.to_numeric(info.get("winner_runs"), errors="coerce"),
        "win_by_wickets": pd.to_numeric(info.get("winner_wickets"), errors="coerce"),
        "player_of_match": info.get("player_of_match"),
    }


def tidy_balls(b: pd.DataFrame) -> pd.DataFrame:
    for c in ["runs_off_bat", "extras", "wides", "noballs", "byes", "legbyes", "penalty"]:
        b[c] = pd.to_numeric(b[c], errors="coerce").fillna(0).astype(int)
    b["match_id"] = b["match_id"].astype(str)
    b["over"] = b["ball"].astype(str).str.split(".").str[0].astype(int)       # 0-based over number
    b["phase"] = pd.cut(b["over"], [-1, 5, 14, 99], labels=["powerplay", "middle", "death"]).astype(str)
    b["season"] = pd.to_datetime(b["start_date"]).dt.year                     # "2007/08" -> 2008
    b["total_runs"] = b["runs_off_bat"] + b["extras"]
    return b


def build(zip_bytes: bytes | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    if zip_bytes is None:
        zip_bytes = urllib.request.urlopen(URL, timeout=300).read()
    balls, matches = [], []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for name in z.namelist():
            # only per-match files "<id>.csv" / "<id>_info.csv"; the zip also has all_matches.csv,
            # which repeats every ball and would double-count everything
            hit = MATCH_FILE.match(Path(name).name)
            if not hit:
                continue
            if hit.group(2):
                matches.append(match_row(hit.group(1), parse_info(z.read(name).decode("utf-8"))))
            else:
                balls.append(pd.read_csv(io.BytesIO(z.read(name)), dtype=str, keep_default_na=False))
    b = tidy_balls(pd.concat(balls, ignore_index=True).replace("", pd.NA))
    m = pd.DataFrame(matches).sort_values("date").reset_index(drop=True)
    m["season"] = m["date"].dt.year
    return b, m


def save(b, m):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    b.to_parquet(PROCESSED / "balls.parquet", index=False)
    m.to_parquet(PROCESSED / "matches.parquet", index=False)


def load_processed():
    return pd.read_parquet(PROCESSED / "balls.parquet"), pd.read_parquet(PROCESSED / "matches.parquet")


if __name__ == "__main__":
    b, m = build()
    save(b, m)
    print(f"{len(m)} matches, {len(b)} balls, seasons {m['season'].min()}-{m['season'].max()}")
