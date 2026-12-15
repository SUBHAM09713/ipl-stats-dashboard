import io
import zipfile

import pandas as pd

from src.load import build, parse_info
from src.stats import batting, bowling, season_trends, toss_and_chasing

HEAD = ("match_id,season,start_date,venue,innings,ball,batting_team,bowling_team,striker,non_striker,bowler,"
        "runs_off_bat,extras,wides,noballs,byes,legbyes,penalty,wicket_type,player_dismissed,other_wicket_type,"
        "other_player_dismissed\n")


def ball(mid, inn, b, bat, bowl, striker, bowler, runs=0, wides="", noballs="", byes="", wt="", out=""):
    extras = sum(int(x or 0) for x in (wides, noballs, byes))
    return (f"{mid},2007/08,2008-04-18,\"Stadium A, City\",{inn},{b},{bat},{bowl},{striker},Y,{bowler},{runs},{extras},"
            f"{wides},{noballs},{byes},,,{wt},{out},,\n")


def fake_zip():
    rows = [
        ball(1, 1, "0.1", "T1", "T2", "Ann", "Bob", runs=4),
        ball(1, 1, "0.2", "T1", "T2", "Ann", "Bob", wides="1"),          # wide: not a ball faced
        ball(1, 1, "0.3", "T1", "T2", "Ann", "Bob", runs=6),
        ball(1, 1, "0.4", "T1", "T2", "Ann", "Bob", byes="2"),            # byes: not the bowler's
        ball(1, 1, "16.1", "T1", "T2", "Ann", "Bob", wt="run out", out="Ann"),  # run out: not the bowler's wicket
        ball(1, 2, "0.1", "T2", "T1", "Cat", "Dan", runs=1),
        ball(1, 2, "0.2", "T2", "T1", "Cat", "Dan", wt="bowled", out="Cat"),
        ball(1, 3, "0.1", "T2", "T1", "Cat", "Dan", runs=6),             # super over: ignored
    ]
    info = ("version,2.2.0\ninfo,team,T1\ninfo,team,T2\ninfo,season,2007/08\ninfo,date,2008/04/18\n"
            "info,venue,\"Stadium A, City\"\ninfo,toss_winner,T2\ninfo,toss_decision,field\ninfo,winner,T1\n"
            "info,winner_runs,11\ninfo,player,T1,Ann\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("1.csv", HEAD + "".join(rows))
        z.writestr("1_info.csv", info)
        z.writestr("README.txt", "x")
        z.writestr("all_matches.csv", HEAD + "".join(rows))      # combined file: must not be counted twice
    return buf.getvalue()


def test_parse_info():
    i = parse_info("version,2\ninfo,team,A\ninfo,team,B\ninfo,winner,A\ninfo,player,A,X\n")
    assert i["teams"] == ["A", "B"] and i["winner"] == "A" and "player" not in i


def test_build_and_stats():
    b, m = build(fake_zip())
    assert len(b) == 8                                   # each ball once, despite all_matches.csv
    assert len(m) == 1 and m.loc[0, "season"] == 2008 and m.loc[0, "win_by_runs"] == 11
    assert set(b["phase"]) == {"powerplay", "death"}
    bat = batting(b)
    assert bat.loc["Ann", "runs"] == 10 and bat.loc["Ann", "balls"] == 4        # wide excluded
    assert bat.loc["Ann", "strike_rate"] == 250.0 and bat.loc["Ann", "outs"] == 1
    assert bat.loc["Cat", "runs"] == 1                                           # super-over six ignored
    bowl = bowling(b)
    assert bowl.loc["Bob", "runs"] == 11 and bowl.loc["Bob", "balls"] == 4       # 4+1(wide)+6, byes excluded
    assert bowl.loc["Bob", "wickets"] == 0 and bowl.loc["Dan", "wickets"] == 1
    s = season_trends(b)
    assert s.loc[2008, "matches"] == 1 and s.loc[2008, "avg_innings_total"] == (13 + 1) / 2
    t, overall = toss_and_chasing(m)
    assert overall["toss_winner_won_pct"] == 0.0 and overall["chasing_team_won_pct"] == 0.0
    assert t.loc[2008, "chose_to_field_pct"] == 100.0


def test_venue_aliases_are_merged():
    from src.stats import venues
    m = pd.DataFrame({"match_id": ["1", "2"], "venue": ["Feroz Shah Kotla", "Arun Jaitley Stadium, Delhi"]})
    b = pd.DataFrame({"match_id": ["1", "2"], "innings": ["1", "1"], "total_runs": [150, 170]})
    v = venues(b, m, min_matches=1)
    assert v.loc["Arun Jaitley Stadium", "matches"] == 2 and v.loc["Arun Jaitley Stadium", "avg_first_innings"] == 160
