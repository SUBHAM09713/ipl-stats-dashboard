"""Cricket statistics from ball-by-ball rows. Conventions follow standard scoring:
- a batter's balls faced exclude wides; strike rate = 100 * runs / balls faced
- runs conceded by a bowler = runs off the bat + wides + no-balls (byes and leg-byes are not the bowler's)
- a bowler's wickets exclude run outs, retired hurt/out and obstructing the field
- a legal ball is one that is not a wide or a no-ball (6 legal balls = 1 over)
Super overs (innings 3+) are left out of everything."""

import numpy as np
import pandas as pd

# grounds that were renamed, or appear under two names, in the source data
VENUE_ALIASES = {
    "Feroz Shah Kotla": "Arun Jaitley Stadium",
    "Sardar Patel Stadium": "Narendra Modi Stadium",
    "Punjab Cricket Association IS Bindra Stadium": "Punjab Cricket Association Stadium",
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
}
NOT_BOWLER_WICKETS = {"run out", "retired hurt", "retired out", "obstructing the field"}


def regular(b):
    return b[pd.to_numeric(b["innings"]) <= 2]


def legal(b):
    return (b["wides"] == 0) & (b["noballs"] == 0)


def batting(b, min_runs=0):
    b = regular(b)
    faced = b[b["wides"] == 0]
    g = faced.groupby("striker")
    out = pd.DataFrame({"runs": g["runs_off_bat"].sum(), "balls": g.size(),
                        "fours": g["runs_off_bat"].apply(lambda s: (s == 4).sum()),
                        "sixes": g["runs_off_bat"].apply(lambda s: (s == 6).sum())})
    dismissed = pd.concat([b["player_dismissed"], b["other_player_dismissed"]]).dropna()
    out["outs"] = dismissed.value_counts().reindex(out.index).fillna(0).astype(int)
    out["average"] = (out["runs"] / out["outs"].replace(0, np.nan)).round(2)
    out["strike_rate"] = (100 * out["runs"] / out["balls"]).round(1)
    return out[out["runs"] >= min_runs].sort_values("runs", ascending=False)


def bowling(b, min_balls=0):
    b = regular(b).copy()
    b["conceded"] = b["runs_off_bat"] + b["wides"] + b["noballs"]
    b["legal"] = legal(b)
    b["bowler_wicket"] = b["wicket_type"].notna() & ~b["wicket_type"].isin(NOT_BOWLER_WICKETS)
    g = b.groupby("bowler")
    out = pd.DataFrame({"balls": g["legal"].sum(), "runs": g["conceded"].sum(), "wickets": g["bowler_wicket"].sum()})
    out["economy"] = (6 * out["runs"] / out["balls"]).round(2)
    out["average"] = (out["runs"] / out["wickets"].replace(0, np.nan)).round(2)
    out["dot_ball_pct"] = (100 * b[b["legal"]].assign(dot=lambda d: d["total_runs"] == 0)
                           .groupby("bowler")["dot"].mean()).reindex(out.index).round(1)
    return out[out["balls"] >= min_balls].sort_values("wickets", ascending=False)


def season_trends(b):
    b = regular(b).copy()
    b["legal"] = legal(b)
    g = b.groupby("season")
    out = pd.DataFrame({"matches": g["match_id"].nunique(),
                        "run_rate": (6 * g["total_runs"].sum() / g["legal"].sum()).round(2),
                        "sixes_per_match": (g["runs_off_bat"].apply(lambda s: (s == 6).sum()) / g["match_id"].nunique()).round(1)})
    totals = b.groupby(["season", "match_id", "innings"])["total_runs"].sum()
    out["avg_innings_total"] = totals.groupby("season").mean().round(1)
    out["totals_200_plus"] = (totals >= 200).groupby("season").sum()
    ph = b.groupby(["season", "phase"]).apply(lambda d: 6 * d["total_runs"].sum() / d["legal"].sum(),
                                              include_groups=False).unstack().round(2)
    return out.join(ph.add_prefix("run_rate_"))


def toss_and_chasing(m):
    """Win rate of the toss winner and of the team batting second, per season.
    Matches with no winner (no result, tie decided by super over still has a winner) are excluded."""
    d = m[m["winner"].notna() & m["toss_winner"].notna()].copy()
    d["toss_winner_won"] = d["toss_winner"] == d["winner"]
    chased = np.where(d["toss_decision"] == "field", d["toss_winner"],
                      np.where(d["toss_winner"] == d["team1"], d["team2"], d["team1"]))
    d["chasing_team_won"] = chased == d["winner"]
    d["chose_to_field"] = d["toss_decision"] == "field"
    g = d.groupby("season")
    out = pd.DataFrame({"matches_with_result": g.size(),
                        "toss_winner_won_pct": (100 * g["toss_winner_won"].mean()).round(1),
                        "chasing_team_won_pct": (100 * g["chasing_team_won"].mean()).round(1),
                        "chose_to_field_pct": (100 * g["chose_to_field"].mean()).round(1)})
    overall = {"matches_with_result": int(len(d)),
               "toss_winner_won_pct": round(100 * d["toss_winner_won"].mean(), 1),
               "chasing_team_won_pct": round(100 * d["chasing_team_won"].mean(), 1)}
    return out, overall


def venues(b, m, min_matches=20):
    first = regular(b)[pd.to_numeric(regular(b)["innings"]) == 1]
    tot = first.groupby("match_id")["total_runs"].sum().rename("first_innings_total")
    d = m.set_index("match_id").join(tot, how="inner")
    d["venue_short"] = (d["venue"].str.split(",").str[0].str.replace(r"\s*\(.*\)", "", regex=True)
                        .str.strip().replace(VENUE_ALIASES))
    g = d.groupby("venue_short")
    out = pd.DataFrame({"matches": g.size(), "avg_first_innings": g["first_innings_total"].mean().round(1)})
    return out[out["matches"] >= min_matches].sort_values("avg_first_innings", ascending=False)
