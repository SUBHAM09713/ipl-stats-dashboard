# 🏏 IPL Stats Dashboard (2008–2026, ball by ball)

[![tests](https://github.com/SUBHAM09713/ipl-stats-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/SUBHAM09713/ipl-stats-dashboard/actions/workflows/tests.yml)

> **Highlights**
> - Every IPL ball from 2008 to 2026: **1,243 matches, 295,732 deliveries**, parsed from Cricsheet's per-match files
> - Statistics follow the scoring conventions (wides aren't balls faced, byes aren't the bowler's runs, run-outs aren't the bowler's wickets), and **each rule has a test**
> - Interactive **Streamlit dashboard**: season range filter, batting and bowling leaderboards, toss and venue analysis
> - Findings: scoring has jumped since 2023 (run rate **8.5 → 9.9**, 200+ totals **18 → 65** a season), and chasing teams win **54.7%** of matches
>
> **Tech:** Python · pandas · Parquet · matplotlib · Streamlit · pytest

## Data

[Cricsheet](https://cricsheet.org/downloads/) ball-by-ball data (`ipl_male_csv2.zip`), licensed [ODC-BY 1.0](https://opendatacommons.org/licenses/by/1-0/). The zip has one file per match plus `all_matches.csv`, which repeats every ball; reading both double-counts everything, so the loader only takes the per-match files (there's a test for this, added after I made exactly that mistake). Super overs are excluded from all statistics.

Processed tables are committed in `data/processed/` so the dashboard runs without downloading anything. The last match in this copy is the 2026 final (31 May 2026).

## What the data shows

![scoring trends](assets/scoring_trends.png)

| Season | Run rate | Powerplay | Death overs (16–20) | Avg innings total | 200+ totals |
|---|---|---|---|---|---|
| 2008 | 8.31 | 7.70 | 9.95 | 154.6 | 11 |
| 2013 | 7.68 | 6.93 | 9.57 | 148.3 | 4 |
| 2018 | 8.65 | 8.42 | 10.14 | 165.8 | 15 |
| 2022 | 8.54 | 7.82 | 10.45 | 164.8 | 18 |
| 2023 | 8.99 | 8.72 | 10.49 | 174.7 | 37 |
| 2024 | 9.56 | 9.47 | 11.21 | 182.9 | 41 |
| 2025 | 9.63 | 9.61 | 10.96 | 181.5 | 52 |
| 2026 | 9.88 | 10.10 | 10.79 | 186.7 | 65 |

- **Scoring was flat for 15 years, then jumped.** From 2008 to 2022 the run rate stayed between 7.5 and 8.7. From 2023 it climbed every season to 9.88, and 200+ totals went from 18 (2022) to 65 (2026). 2023 is also when the Impact Player rule (an extra batter in the line-up) came in. The timing matches, but this data alone can't separate the rule from other changes (players, pitches, tactics).
- **The powerplay changed most.** Powerplay scoring rose from 7.82 (2022) to 10.10 runs per over (2026). Until 2022 the death overs were scored about 2.5 runs per over faster than the powerplay; in 2026 the gap was 0.7.

![toss and chasing](assets/toss_and_chasing.png)

- **The toss matters less than people think.** The toss winner won **51.6%** of the 1,218 matches with a result: barely above a coin flip.
- **Chasing has a small edge.** The chasing team won **54.7%** overall. Captains act on it: since 2016, 71–84% of toss winners chose to field in every season except 2020 (54%). The per-season numbers swing a lot (43% to 68%) because each season is only about 60–74 matches.

![top batters](assets/top_batters.png)

**All-time leaders** (full tables in `results/`):

| Batter | Runs | Strike rate | Average | | Bowler | Wickets | Economy | Dot balls |
|---|---|---|---|---|---|---|---|---|
| V Kohli | 9,336 | 134.8 | 40.4 | | YS Chahal | 233 | 8.05 | 32.7% |
| RG Sharma | 7,329 | 132.9 | 29.8 | | B Kumar | 226 | 7.71 | 41.2% |
| S Dhawan | 6,769 | 127.1 | 35.1 | | SP Narine | 207 | 6.79 | 38.4% |
| DA Warner | 6,565 | 139.8 | 40.5 | | PP Chawla | 192 | 7.96 | 34.4% |
| KL Rahul | 5,815 | 139.1 | 46.2 | | JJ Bumrah | 187 | 7.34 | 40.0% |

**Highest-scoring grounds** (average first-innings total, at least 20 matches): Narendra Modi Stadium 180.7, Brabourne 178.5, Ekana 174.8, Chinnaswamy 174.1, Wankhede 173.1. Grounds that changed name (Feroz Shah Kotla → Arun Jaitley Stadium, Motera → Narendra Modi Stadium) are merged. These averages mix eras: a ground used mostly in recent seasons looks higher-scoring partly because everyone scores more now.

## Cross-check

To check the parsing, I compared the totals with published figures:

| Batter | This data | Published | Source |
|---|---|---|---|
| V Kohli | 9,336 | 8,661 after 2025 + 675 in 2026 = 9,336 | [Guinness World Records](https://www.guinnessworldrecords.com/world-records/447480-most-runs-scored-in-the-indian-premier-league), [KhelNow](https://khelnow.com/cricket/what-next-for-virat-kohli-after-ipl-202606) |
| S Dhawan | 6,769 | 6,769 | [Sunday Guardian, Apr 2026](https://sundayguardianlive.com/sports/dc-vs-rcb-virat-kohli-becomes-first-to-score-9000-runs-in-ipl-check-all-his-stats-records-and-most-run-scorers-list-187082/) |
| DA Warner | 6,565 | 6,565 | same |

All three match exactly. Other statistics (averages, bowling) may still differ slightly from official records where conventions differ, e.g. how retired-hurt is counted.

## Run it

```bash
git clone https://github.com/SUBHAM09713/ipl-stats-dashboard.git
cd ipl-stats-dashboard
python -m pip install -r requirements.txt
streamlit run app.py              # uses the committed data/processed/

# rebuild everything from the latest Cricsheet data:
python -m src.load && python -m src.report
```

## Project structure

```
├── app.py            # Streamlit dashboard
├── src/
│   ├── load.py       # Cricsheet zip -> balls.parquet + matches.parquet
│   ├── stats.py      # batting, bowling, season trends, toss/chasing, venues
│   └── report.py     # results/*.csv and assets/*.png
├── data/processed/   # parquet tables (Cricsheet, ODC-BY)
├── results/          # summary.json and full tables
└── tests/            # fake matches with known answers for every scoring rule
```

## Author

**Subham Tirkey** · [GitHub](https://github.com/SUBHAM09713) · [LinkedIn](https://www.linkedin.com/in/subham-tirkey-0bba392a6/)
