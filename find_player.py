from nba_api.stats.static import players
allplayers = players.get_players()
print(len(allplayers))
name = input("Which player would you like to find? ")
playerone = players.find_players_by_full_name(name)
print(playerone)