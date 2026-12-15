"""Compute the tables and charts used in the README and the dashboard.
Usage:  python -m src.report     (after python -m src.load)"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from src.load import load_processed
from src.stats import batting, bowling, season_trends, toss_and_chasing, venues

ROOT = Path(__file__).resolve().parent.parent


def main():
    b, m = load_processed()
    res, assets = ROOT / "results", ROOT / "assets"
    res.mkdir(exist_ok=True); assets.mkdir(exist_ok=True)
    trends = season_trends(b)
    toss, toss_all = toss_and_chasing(m)
    bat, bowl, ven = batting(b, min_runs=1000), bowling(b, min_balls=1200), venues(b, m)
    for name, t in {"season_trends": trends, "toss_by_season": toss, "top_batters": bat,
                    "top_bowlers": bowl, "venues": ven}.items():
        t.to_csv(res / f"{name}.csv")
    summary = {"matches": int(m["match_id"].nunique()), "balls": int(len(b)),
               "seasons": [int(m["season"].min()), int(m["season"].max())],
               "last_match_date": str(m["date"].max().date()), "toss_and_chasing_overall": toss_all,
               "run_rate_first_season": float(trends["run_rate"].iloc[0]),
               "run_rate_last_season": float(trends["run_rate"].iloc[-1])}
    (res / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(trends.to_string())
    print(toss.to_string())

    s = trends.index
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), dpi=120)
    for ph, c in [("powerplay", "#2166ac"), ("middle", "#999"), ("death", "#b2182b")]:
        ax[0].plot(s, trends[f"run_rate_{ph}"], "o-", ms=3, color=c, label=ph)
    ax[0].plot(s, trends["run_rate"], "k-", lw=2, label="whole innings")
    ax[0].set(xlabel="season", ylabel="runs per over", title="Scoring rate by phase of the innings")
    ax[0].legend(frameon=False, fontsize=8)
    ax[1].bar(s, trends["totals_200_plus"], color="#b2182b")
    ax[1].set(xlabel="season", ylabel="innings", title="Innings totals of 200 or more")
    for a in ax:
        a.grid(alpha=.3); a.xaxis.set_major_locator(MaxNLocator(integer=True))
    fig.tight_layout(); fig.savefig(assets / "scoring_trends.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=120)
    ax.plot(toss.index, toss["chose_to_field_pct"], "o-", ms=3, label="toss winners choosing to field")
    ax.plot(toss.index, toss["chasing_team_won_pct"], "o-", ms=3, label="matches won by the chasing team")
    ax.plot(toss.index, toss["toss_winner_won_pct"], "o-", ms=3, label="matches won by the toss winner")
    ax.axhline(50, color="k", lw=.8, ls="--")
    ax.set(xlabel="season", ylabel="%", title="Toss and chasing"); ax.legend(frameon=False, fontsize=8)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(assets / "toss_and_chasing.png"); plt.close(fig)

    top = bat.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.6), dpi=120)
    sc = ax.scatter(top["strike_rate"], top["average"], s=top["runs"] / 25, alpha=.6, color="#2166ac")
    for name, r in top.iterrows():
        ax.annotate(name, (r["strike_rate"], r["average"]), fontsize=7, xytext=(4, 2), textcoords="offset points")
    ax.set(xlabel="strike rate", ylabel="batting average",
           title="Top 15 IPL run-scorers: average vs strike rate (bubble = runs)")
    ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(assets / "top_batters.png"); plt.close(fig)


if __name__ == "__main__":
    main()
