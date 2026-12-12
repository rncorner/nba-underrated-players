# nba prop research

streamlit app i made to look up nba player props. pick tonight's game, pick a player,
pick a stat and a line, and it shows how often they've hit it this season.

just past results, not predictions or betting advice

## what it does
- hit rate at your line + games at or over
- season avg vs last 5 avg
- last 20 games chart with a hit/miss strip
- last 5/10/15/20 averages
- hit rate at nearby lines
- recent games

stats: PTS, REB, AST, 3PM, STL, BLK, TOV, and combos PR, PA, RA, PRA

## running it
pip install -r requirements.txt
python daily.py
streamlit run app.py

daily.py saves tonight's games and every player's game log to data/nba.db. it only uses
cdn.nba.com (the live scoreboard and box scores) because stats.nba.com blocks cloud servers.
it's an incremental load: games it already saved are skipped, so each run only downloads
the games finished since the last run

a github actions workflow (.github/workflows/update.yml) runs daily.py every day at
17:00 UTC and commits the new database, so the app updates by itself

there's also find_player.py if you want to look up a player in the terminal instead

## files
- app.py - the streamlit app
- daily.py - daily incremental update of the database (used by github actions)
- pipeline.py - first version of the pipeline (uses stats.nba.com, only works from a home computer)
- today.py - functions for game logs, rosters, averages, hit rates
- find_player.py - terminal version