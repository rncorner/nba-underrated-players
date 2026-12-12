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
python pipeline.py
streamlit run app.py

pipeline.py pulls tonight's games, rosters, and game logs from nba_api and saves them
to data/nba.db. the app only reads from the database because stats.nba.com blocks
cloud servers. run the pipeline again whenever you want fresh data

there's also find_player.py if you want to look up a player in the terminal instead

## files
- app.py - the streamlit app
- pipeline.py - builds the database
- today.py - functions for game logs, rosters, averages, hit rates
- find_player.py - terminal version