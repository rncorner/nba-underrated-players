from nba_api.stats.static import players
from nba_api.stats.endpoints import PlayerGameLog
import time

# --- ADDED: Custom headers to mimic a real browser ---
# This helps bypass the bot detection on stats.nba.com[reference:4][reference:5]
custom_headers = {
    'Host': 'stats.nba.com',
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.nba.com/',
    'Origin': 'https://www.nba.com',
    'x-nba-stats-origin': 'stats',
    'x-nba-stats-token': 'true',
    'Connection': 'keep-alive',
}

allplayers = players.get_players()
print(len(allplayers))
name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)
print(playerone[0]['id'])
season = '2025-26'
player_id = playerone[0]['id']

result = None  # <-- ADDED: Initialize result to avoid NameError
for attempt in range(5):
    try:
        time.sleep(2)
        # --- MODIFIED: Added the custom headers to the request ---
        result = PlayerGameLog(
            player_id=player_id,
            season=season,
            timeout=60,
            headers=custom_headers  # Apply the headers here
        )
        print("Got it!")
        break
    except Exception as e:
        print(f"Attempt {attempt+1} failed: {e}")
        time.sleep(5)

# --- MODIFIED: Safe check before using the result ---
if result is None:
    print("\nAll attempts failed. The server is blocking the request.")
    print("The next step is to use a proxy (see explanation below).")
else:
    games = result.player_game_log.get_data_frame()
    print(games.head())