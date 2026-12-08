from nba_api.live.nba.endpoints import scoreboard
from nba_api.stats.endpoints import PlayerGameLog
from nba_api.stats.endpoints import CommonTeamRoster
import questionary
import pandas as pd

def get_game(player_id, season):
    result = PlayerGameLog(player_id = player_id, season = season, timeout=60)
    gamelog = result.player_game_log.get_data_frame()
    gamelog['PR'] = gamelog['PTS'] + gamelog['REB']
    gamelog['PRA'] = gamelog['PTS'] + gamelog['REB'] + gamelog['AST']
    gamelog['PA'] = gamelog['PTS'] + gamelog['AST']
    gamelog['RA'] = gamelog['REB'] + gamelog['AST']
  
    return gamelog

def show_averages(gamelog, query):
    print("\n--- Last 5/10/15/20 ---")
    mynumbers = [5, 10, 15, 20]
    for num in mynumbers:
        subset = gamelog.head(num)
        avgstats = subset[query].mean()
        accgames = len(subset)
        print(f"Last {accgames} games {query}: {avgstats:.2f}")

def calc_hit_rate(gamelog, query, line):
    overunder = gamelog[query] >= line
    total = len(gamelog)
    numofgm = overunder.sum()
    rate = (numofgm/total) * 100
    return numofgm, total, rate

def hit_rate(gamelog, query, line):
    numofgm, total, rate = calc_hit_rate(gamelog, query, line)
    print(f"{numofgm} of {total} at or over {line} → Hit rate is {rate:.1f}%")

def lines_table(gamelog, query, line): 
    rows = []
    for l in [line - 2, line - 1, line, line + 1, line + 2]:
        rate = (gamelog[query] >= l).mean() * 100
        rows.append({'LINE': l, 'HIT %': round(rate, 1)})
    return pd.DataFrame(rows)
def averages_table(gamelog, query):
    rows = []
    mynumbers = [5, 10, 15, 20]
    for num in mynumbers:
        subset = gamelog.head(num)
        avgstats = subset[query].mean()
        accgames = len(subset)
        rows.append({'GAMES': accgames, 'AVG': round(avgstats, 1)})
    return pd.DataFrame(rows)
def get_roster(team_id, season):
    roster_result = CommonTeamRoster(team_id=team_id, season=season, timeout=60)
    roster = roster_result.common_team_roster.get_data_frame()
    return roster

if __name__ == "__main__":
    season = '2026-27'

    board = scoreboard.ScoreBoard()
    games = board.games.get_dict()
    matchups = []
    for game in games:
        away = game['awayTeam']['teamTricode']
        home = game['homeTeam']['teamTricode']
        matchups.append(questionary.Choice(title=f"{away} @ {home}", value=game))
    picked = questionary.select("Which game?", choices=matchups).ask()
    away_id = picked['awayTeam']['teamId']
    home_id = picked['homeTeam']['teamId']

    teams = []
    teams.append(questionary.Choice(title=picked['awayTeam']['teamTricode'], value = away_id))
    teams.append(questionary.Choice(title=picked['homeTeam']['teamTricode'], value = home_id))

    team_id = questionary.select("Which team?", choices=teams).ask()

    roster = get_roster(team_id, season)
    players = []
    for index, row in roster.iterrows():
        players.append(questionary.Choice(title=row['PLAYER'], value=row['PLAYER_ID']))
    player_id = questionary.select("Which player?", choices=players).ask()

    gamelog = get_game(player_id, season)

    stats = ["PTS", "REB", "AST", "PRA", "FG3M", "STL", "BLK", "TOV", "PR", "PA", "RA"]
    query = questionary.select('Which stat?', choices=stats).ask()
    print("\n--- ALL GAMES ---")
    recent = gamelog[['GAME_DATE','MATCHUP',query]]
    print(recent)
    show_averages(gamelog, query)
    line = float(input(f"Line for {query}: "))
    hit_rate(gamelog, query, line)
    is_away = gamelog['MATCHUP'].str.contains('@') 
    is_home = gamelog['MATCHUP'].str.contains('vs') 
    away_games = gamelog[is_away]
    home_games = gamelog[is_home]

    print("\n--- HOME ---")
    hit_rate(home_games, query, line)
    print("\n--- AWAY ---")
    hit_rate(away_games, query, line)

    if team_id == away_id:
        opp = picked['homeTeam']['teamTricode']
    else:
        opp = picked['awayTeam']['teamTricode']
    vs_opp = gamelog[gamelog['MATCHUP'].str.contains(opp)]
    print(f"\n--- VS {opp} ---")
    if len(vs_opp) == 0:
        print(f"No games vs {opp} yet this season")
    else:
        hit_rate(vs_opp, query, line)

    print("\n--- LAST 10 ---")
    last10 = gamelog.head(10)
    hit_rate(last10, query, line)

    print("\n--- LINE COMPARISON ---")
    print(lines_table(gamelog, query, line))
