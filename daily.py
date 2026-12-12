"""Daily update for data/nba.db that only uses cdn.nba.com.

stats.nba.com (rosters, PlayerGameLog) blocks cloud servers like GitHub Actions,
but cdn.nba.com (live scoreboard, box scores) does not. So instead of asking for
each player's whole game log, this script builds the game logs itself from
box scores, one finished game at a time.

It's an incremental load: games already saved are listed in the loaded_games
table and skipped, so a daily run only downloads last night's games.
The first run downloads every finished game of the season (a few minutes).
"""
import os
import re
import sqlite3
import time

import pandas as pd
from nba_api.live.nba.endpoints import boxscore, scoreboard

DB_PATH = "data/nba.db"
SEASON_PREFIX = "00226"   # 002 = regular season, 26 = the 2026-27 season
SEASON_ID = "22026"       # same value PlayerGameLog used in SEASON_ID
CUP_GAMES = range(1201, 1231)   # NBA Cup / rescheduled games get numbers 1201-1230


def make_game_id(number):
    # 5 -> "0022600005"
    return f"{SEASON_PREFIX}{number:05d}"


def game_number(game_id):
    # "0022600005" -> 5
    return int(game_id[-5:])


def to_minutes(clock):
    # Box scores write minutes like "PT32M10.00S". Turn that into 32.
    match = re.match(r"PT(\d+)M([\d.]+)S", clock or "")
    if not match:
        return 0
    return round(int(match.group(1)) + float(match.group(2)) / 60)


def player_rows(box):
    """One row per player who played, in the same columns PlayerGameLog used."""
    game_date = pd.Timestamp(box["gameEt"][:10]).strftime("%b %d, %Y")
    away = box["awayTeam"]
    home = box["homeTeam"]
    rows = []

    for team, opponent, is_home in [(away, home, False), (home, away, True)]:
        if is_home:
            matchup = f"{team['teamTricode']} vs. {opponent['teamTricode']}"
        else:
            matchup = f"{team['teamTricode']} @ {opponent['teamTricode']}"
        wl = "W" if team["score"] > opponent["score"] else "L"

        for player in team["players"]:
            if player.get("played") != "1":   # skip players who didn't get in the game
                continue
            s = player["statistics"]
            rows.append({
                "SEASON_ID": SEASON_ID,
                "PLAYER_ID": player["personId"],
                "Game_ID": box["gameId"],
                "GAME_DATE": game_date,
                "MATCHUP": matchup,
                "WL": wl,
                "MIN": to_minutes(s["minutes"]),
                "FGM": s["fieldGoalsMade"],
                "FGA": s["fieldGoalsAttempted"],
                "FG_PCT": s["fieldGoalsPercentage"],
                "FG3M": s["threePointersMade"],
                "FG3A": s["threePointersAttempted"],
                "FG3_PCT": s["threePointersPercentage"],
                "FTM": s["freeThrowsMade"],
                "FTA": s["freeThrowsAttempted"],
                "FT_PCT": s["freeThrowsPercentage"],
                "OREB": s["reboundsOffensive"],
                "DREB": s["reboundsDefensive"],
                "REB": s["reboundsTotal"],
                "AST": s["assists"],
                "STL": s["steals"],
                "BLK": s["blocks"],
                "TOV": s["turnovers"],
                "PF": s["foulsPersonal"],
                "PTS": s["points"],
                "PLUS_MINUS": s["plusMinusPoints"],
                "PLAYER": player["name"],
                "TEAM_ID": team["teamId"],
                "SORT_DATE": box["gameEt"][:10],   # 2026-12-07, sorts correctly as text
            })
    return rows


def table_exists(conn, name):
    found = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return found is not None


os.makedirs("data", exist_ok=True)
conn = sqlite3.connect(DB_PATH)

# ---- What do we already have? ----
# loaded_games is the list of games already saved. If it's missing, this is the
# first run: the old gamelogs (from pipeline.py) only covered a few teams, so start over.
if table_exists(conn, "loaded_games"):
    loaded = set(pd.read_sql("SELECT GAME_ID FROM loaded_games", conn)["GAME_ID"])
    old_logs = pd.read_sql("SELECT * FROM gamelogs", conn)
else:
    loaded = set()
    old_logs = pd.DataFrame()
print(f"{len(loaded)} games already saved")

# ---- Extract: tonight's slate (also tells us roughly how far the season has got) ----
board = scoreboard.ScoreBoard()
slate_date = board.score_board_date
tonight = board.games.get_dict()
print(f"{len(tonight)} games on the slate for {slate_date}")

# Regular game numbers go up in order, so only check up to a bit past the newest
# one we know about. NBA Cup games (1201-1230) are always checked.
known = [game_number(g) for g in loaded] + [game_number(g["gameId"]) for g in tonight]
regular_known = [n for n in known if n < 1201]
highest = max(regular_known) if regular_known else 0
to_check = [n for n in range(1, highest + 16)] + list(CUP_GAMES)
to_check = [make_game_id(n) for n in to_check if make_game_id(n) not in loaded]
print(f"checking {len(to_check)} game ids for new finished games")

# ---- Extract: box scores of finished games we don't have yet ----
new_rows = []
new_games = []
for game_id in to_check:
    try:
        box = boxscore.BoxScore(game_id, timeout=30).game.get_dict()
    except Exception:
        # No box score yet (game not played) comes back as an empty page -> skip it
        continue
    finally:
        time.sleep(0.2)   # be polite to the server

    if box["gameStatus"] != 3:   # 1 = not started, 2 = in progress, 3 = final
        continue

    rows = player_rows(box)
    new_rows.extend(rows)
    new_games.append(game_id)
    print(f"  + {box['awayTeam']['teamTricode']} @ {box['homeTeam']['teamTricode']} "
          f"({box['gameEt'][:10]}): {len(rows)} players")

print(f"{len(new_games)} new games")

# ---- Transform: add the new rows to the old ones ----
gamelogs = pd.concat([old_logs, pd.DataFrame(new_rows)], ignore_index=True)

if len(gamelogs) == 0:
    print("No game logs at all, so the database was NOT updated. Try again later.")
    conn.close()
    exit()

gamelogs = gamelogs.drop_duplicates(["PLAYER_ID", "Game_ID"])
gamelogs["PR"] = gamelogs["PTS"] + gamelogs["REB"]
gamelogs["PRA"] = gamelogs["PTS"] + gamelogs["REB"] + gamelogs["AST"]
gamelogs["PA"] = gamelogs["PTS"] + gamelogs["AST"]
gamelogs["RA"] = gamelogs["REB"] + gamelogs["AST"]
# Newest game first, like the NBA API. The app reads rows in saved order.
gamelogs = gamelogs.sort_values(["SORT_DATE", "Game_ID"], ascending=False)

# Rosters: each player belongs to the team of his most recent game (handles trades).
# Order players by average minutes, so starters come first in the app's player menu.
latest = gamelogs.drop_duplicates("PLAYER_ID")[["TEAM_ID", "PLAYER", "PLAYER_ID"]]
avg_min = gamelogs.groupby("PLAYER_ID")["MIN"].mean().rename("AVG_MIN").reset_index()
rosters = latest.merge(avg_min, on="PLAYER_ID").sort_values("AVG_MIN", ascending=False)
rosters = rosters.rename(columns={"TEAM_ID": "TeamID"})

games = pd.DataFrame(
    [{
        "GAME_ID": g["gameId"],
        "AWAY_ID": g["awayTeam"]["teamId"],
        "AWAY": g["awayTeam"]["teamTricode"],
        "AWAY_NAME": g["awayTeam"]["teamName"],
        "HOME_ID": g["homeTeam"]["teamId"],
        "HOME": g["homeTeam"]["teamTricode"],
        "HOME_NAME": g["homeTeam"]["teamName"],
    } for g in tonight],
    columns=["GAME_ID", "AWAY_ID", "AWAY", "AWAY_NAME", "HOME_ID", "HOME", "HOME_NAME"],
)

# GitHub's computers run on UTC time, so write the time in US Eastern on purpose
updated_at = pd.Timestamp.now(tz="America/New_York").strftime("%b %d, %Y %I:%M %p ET")
meta = pd.DataFrame([{"UPDATED_AT": updated_at, "GAME_DATE": slate_date}])

# ---- Load ----
gamelogs.to_sql("gamelogs", conn, if_exists="replace", index=False)
rosters.to_sql("rosters", conn, if_exists="replace", index=False)
games.to_sql("games", conn, if_exists="replace", index=False)
meta.to_sql("meta", conn, if_exists="replace", index=False)
pd.DataFrame({"GAME_ID": sorted(loaded | set(new_games))}).to_sql(
    "loaded_games", conn, if_exists="replace", index=False
)
conn.close()

# ---- Verify ----
conn = sqlite3.connect(DB_PATH)
for table in ["games", "rosters", "gamelogs", "loaded_games", "meta"]:
    n = pd.read_sql(f"SELECT COUNT(*) AS n FROM {table}", conn)["n"].iloc[0]
    print(f"{table}: {n} rows")
conn.close()
