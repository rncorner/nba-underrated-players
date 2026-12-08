import os
import sqlite3
import time

import pandas as pd
from nba_api.live.nba.endpoints import scoreboard

import today

SEASON = "2026-27"
DB_PATH = "data/nba.db"

os.makedirs("data", exist_ok=True)

# ---- Extract: tonight's slate ----
games = scoreboard.ScoreBoard().games.get_dict()
print(f"{len(games)} games on the slate")

game_rows = []
roster_tables = []
log_tables = []

for game in games:
    game_rows.append({
        "GAME_ID": game["gameId"],
        "AWAY_ID": game["awayTeam"]["teamId"],
        "AWAY": game["awayTeam"]["teamTricode"],
        "AWAY_NAME": game["awayTeam"]["teamName"],
        "HOME_ID": game["homeTeam"]["teamId"],
        "HOME": game["homeTeam"]["teamTricode"],
        "HOME_NAME": game["homeTeam"]["teamName"],
    })

    for team in [game["awayTeam"], game["homeTeam"]]:
        team_id = team["teamId"]        # the number the API needs
        team_name = team["teamName"]    # the name, just for the messages
        try:
            roster = today.get_roster(team_id, SEASON)
        except Exception as e:
            print(f"  ! roster failed for {team_name}: {e}")
            time.sleep(1)
            continue

        roster_tables.append(roster)
        print(f"\n  roster {team_name}: {len(roster)} players")
        time.sleep(1)

        for _, row in roster.iterrows():
            try:
                log = today.get_game(row["PLAYER_ID"], SEASON)
            except Exception as e:
                print(f"    ! log failed for {row['PLAYER']}: {e}")
                time.sleep(1)
                continue

            # The log already has "Player_ID". SQLite ignores capitals in column names,
            # so adding a second "PLAYER_ID" column breaks the save. Rename it instead.
            log = log.rename(columns={"Player_ID": "PLAYER_ID"})
            log["PLAYER"] = row["PLAYER"]
            log_tables.append(log)
            print(f"    {row['PLAYER']}: {len(log)} games")
            time.sleep(1)

# ---- Stop early if nothing was collected ----
# (no games tonight, or every API call failed). Keeps yesterday's database instead of crashing.
if len(roster_tables) == 0 or len(log_tables) == 0:
    print("Nothing collected, so the database was NOT updated. Try again later.")
    exit()

# ---- Load: write tables ----
conn = sqlite3.connect(DB_PATH)
pd.DataFrame(game_rows).to_sql("games", conn, if_exists="replace", index=False)
pd.concat(roster_tables, ignore_index=True).to_sql("rosters", conn, if_exists="replace", index=False)
pd.concat(log_tables, ignore_index=True).to_sql("gamelogs", conn, if_exists="replace", index=False)
# One-row table with the time this ran, so the app can show "Data updated ..."
pd.DataFrame([{"UPDATED_AT": pd.Timestamp.now().strftime("%b %d, %Y %I:%M %p")}]).to_sql(
    "meta", conn, if_exists="replace", index=False
)
conn.close()

# ---- Verify ----
conn = sqlite3.connect(DB_PATH)
for table in ["games", "rosters", "gamelogs", "meta"]:
    n = pd.read_sql(f"SELECT COUNT(*) AS n FROM {table}", conn)["n"].iloc[0]
    print(f"{table}: {n} rows")
conn.close()