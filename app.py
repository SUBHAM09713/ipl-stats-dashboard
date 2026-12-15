"""IPL stats dashboard.  Run:  streamlit run app.py
Data: Cricsheet (cricsheet.org), ODC-BY 1.0. Built by src.load from ball-by-ball records."""

import pandas as pd
import streamlit as st

from src.load import load_processed
from src.stats import batting, bowling, legal, regular, season_trends, toss_and_chasing, venues

st.set_page_config(page_title="IPL stats", page_icon="🏏", layout="wide")


@st.cache_data
def data():
    return load_processed()


b, m = data()
seasons = sorted(m["season"].unique())
st.title("🏏 IPL ball-by-ball stats")
st.caption(f"{m['match_id'].nunique():,} matches, {len(b):,} balls, {seasons[0]}–{seasons[-1]}. "
           "Data: Cricsheet (ODC-BY 1.0). Super overs excluded.")

lo, hi = st.select_slider("Seasons", options=seasons, value=(seasons[0], seasons[-1]))
bs, ms = b[b["season"].between(lo, hi)], m[m["season"].between(lo, hi)]

tab1, tab2, tab3, tab4 = st.tabs(["Scoring trends", "Batters", "Bowlers", "Toss & venues"])

with tab1:
    t = season_trends(bs)
    c1, c2, c3 = st.columns(3)
    rb = regular(bs)
    c1.metric("Runs per over", f"{6 * rb['total_runs'].sum() / legal(rb).sum():.2f}")
    c2.metric("Average innings total", f"{t['avg_innings_total'].mean():.0f}")
    c3.metric("200+ totals", int(t["totals_200_plus"].sum()))
    st.line_chart(t[["run_rate_powerplay", "run_rate_middle", "run_rate_death", "run_rate"]])
    st.bar_chart(t["sixes_per_match"])
    st.dataframe(t, width="stretch")

with tab2:
    min_runs = st.number_input("Minimum runs", 0, 5000, 500, 100)
    bat = batting(bs, min_runs=min_runs)
    who = st.text_input("Find a batter (Cricsheet names, e.g. 'V Kohli')")
    if who:
        bat = bat[bat.index.str.contains(who, case=False)]
    st.dataframe(bat, width="stretch")

with tab3:
    min_balls = st.number_input("Minimum balls bowled", 0, 4000, 600, 120)
    bowl = bowling(bs, min_balls=min_balls)
    sort = st.radio("Sort by", ["wickets", "economy", "dot_ball_pct"], horizontal=True)
    st.dataframe(bowl.sort_values(sort, ascending=(sort == "economy")), width="stretch")

with tab4:
    toss, overall = toss_and_chasing(ms)
    c1, c2 = st.columns(2)
    c1.metric("Toss winner won the match", f"{overall['toss_winner_won_pct']}%")
    c2.metric("Chasing team won", f"{overall['chasing_team_won_pct']}%")
    st.line_chart(toss[["chose_to_field_pct", "chasing_team_won_pct", "toss_winner_won_pct"]])
    st.subheader("Venues (at least 10 matches in the selected seasons)")
    st.dataframe(venues(bs, ms, min_matches=10), width="stretch")
