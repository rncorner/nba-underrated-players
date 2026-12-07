from nba_api.live.nba.endpoints import scoreboard
import questionary
board = scoreboard.ScoreBoard()
games = board.games.get_dict()
matchups = []
print(len(games))
for game in games:
    away = game['awayTeam']['teamTricode']
    home = game['homeTeam']['teamTricode']
    matchups.append(f"{away} @ {home}")
picked = questionary.select("Which game?", choices=matchups).ask()
print(picked)