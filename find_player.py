from nba_api.stats.static import players
from nba_api.stats.endpoints import PlayerGameLog

allplayers = players.get_players()
print(len(allplayers))
name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)
print(playerone[0]['id'])
season = '2016-17'
player_id = playerone[0]['id']
result = PlayerGameLog(player_id = player_id, season = season, timeout=60)
games = result.player_game_log.get_data_frame()
print(games.head())
recent = games[['GAME_DATE','MATCHUP','PTS']]
print(recent)

