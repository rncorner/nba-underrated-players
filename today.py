from nba_api.live.nba.endpoints import scoreboard
from nba_api.stats.endpoints import CommonTeamRoster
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