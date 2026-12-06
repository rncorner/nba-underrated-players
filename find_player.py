from nba_api.stats.static import players
from nba_api.stats.endpoints import PlayerGameLog
import time

allplayers = players.get_players()
print(len(allplayers))
name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)
print(playerone[0]['id'])
season = '2025-26'
player_id = playerone[0]['id']
for attempt in range(5):
    try:
        time.sleep(2)
        result = PlayerGameLog(player_id = player_id, season = season, timeout=60)
        print("Got it!")
        break
    except Exception as e:
        print(f"Attempt {attempt+1} failed, retrying...")
        time.sleep(5)games = result.player_game_log.get_data_frame()
print(games.head())