from nba_api.live.nba.endpoints import scoreboard
from nba_api.stats.endpoints import PlayerGameLog
from nba_api.stats.endpoints import CommonTeamRoster
import pandas as pd
import questionary

board = scoreboard.ScoreBoard()
games = board.games.get_dict()
matchups = []
print(len(games))
for game in games:
    away = game['awayTeam']['teamTricode']
    home = game['homeTeam']['teamTricode']
    matchups.append(questionary.Choice(title=f"{away} @ {home}", value=game))
picked = questionary.select("Which game?", choices=matchups).ask()
away_id = picked['awayTeam']['teamId']
home_id = picked['homeTeam']['teamId']
print(away_id, home_id)

teams = []
teams.append(questionary.Choice(title=picked['awayTeam']['teamTricode'], value = away_id))
teams.append(questionary.Choice(title=picked['homeTeam']['teamTricode'], value = home_id))

team_id = questionary.select("Which team?", choices=teams).ask()
print(team_id)

season = '2026-27'

roster_result = CommonTeamRoster(team_id = team_id, season = season, timeout=60)
roster = roster_result.common_team_roster.get_data_frame()
print(roster[['PLAYER','PLAYER_ID']])
players = []
for index, row in roster.iterrows():
    players.append(questionary.Choice(title=row['PLAYER'], value=row['PLAYER_ID']))
player_id = questionary.select("Which player?", choices=players).ask()
print(player_id)

result = PlayerGameLog(player_id = player_id, season = season, timeout=60)
gamelog = result.player_game_log.get_data_frame()
print(gamelog.head())


stats = ["PTS", "REB", "AST", "FG3M", "STL", "BLK", "TOV"]
query = questionary.select('Which stat?', choices=stats).ask()
recent = gamelog[['GAME_DATE','MATCHUP',[query]]]
print(recent)
mynumbers = [5, 10, 15, 20]
for num in mynumbers:
    subset = gamelog.head(num)
    avgstats = subset[query].mean()
    accgames = len(subset)
    print(f"Last {accgames} games {query}: {avgstats:.2f}")

line = float(input("What line do you want to calculate?: "))
overunder = gamelog[query] > line
total = len(gamelog)
numofgm = overunder.sum()
rate = (numofgm/total) * 100
print(f"{numofgm} of {total} over {numofgm/total:.1f} → Hit rate is {rate:.1f}%")