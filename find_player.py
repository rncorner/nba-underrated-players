from nba_api.stats.static import players
from nba_api.stats.endpoints import PlayerGameLog
import pandas as pd
import questionary

stats = ["PTS", "REB", "AST", "FG3M", "STL", "BLK", "TOV"]
allplayers = players.get_players()
print(len(allplayers))

name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)
print(playerone[0]['id'])

season = '2026-27'
player_id = playerone[0]['id']
result = PlayerGameLog(player_id = player_id, season = season, timeout=60)
games = result.player_game_log.get_data_frame()
print(games.head())
recent = games[['GAME_DATE','MATCHUP','PTS']]
print(recent)

query = questionary.select('Which stat?', choices=stats).ask()
mynumbers = [5, 10, 15, 20]
for num in mynumbers:
    subset = games.head(num)
    avgstats = subset[query].mean()
    accgames = len(subset)
    print(f"Last {accgames} games {query}: {avgstats:.2f}")

line = float(input("What line do you want to calculate?: "))
overunder = games[query] > line
total = len(games)
numofgm = overunder.sum()
rate = (numofgm/total) * 100
print(numofgm)
print(f"Hit rate is {rate:.1f}")
