from nba_api.stats.static import players
import questionary
from today import get_game, show_averages, hit_rate

stats = ["PTS", "REB", "AST", "PRA", "FG3M", "STL", "BLK", "TOV", "PR", "PA", "RA"]

name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)

season = '2026-27'
player_id = playerone[0]['id']
games = get_game(player_id, season)

query = questionary.select('Which stat?', choices=stats).ask()
print("\n--- ALL GAMES ---")
recent = games[['GAME_DATE','MATCHUP',query]]
print(recent)
show_averages(games, query)

line = float(input("What line do you want to calculate?: "))
hit_rate(games, query, line)