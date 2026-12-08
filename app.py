import pandas as pd
import streamlit as st
from nba_api.live.nba.endpoints import scoreboard

import today

st.set_page_config(
    page_title="NBA prop research",
    page_icon=":material/sports_basketball:",
    layout="wide",
)

SEASON = "2026-27"
STATS = ["PTS", "REB", "AST", "FG3M", "STL", "BLK", "TOV", "PR", "PRA", "PA", "RA"]


def logo_url(team_id):
    return f"https://cdn.nba.com/logos/nba/{team_id}/global/L/logo.svg"


def headshot_url(player_id):
    return f"https://cdn.nba.com/headshots/nba/latest/1040x760/{player_id}.png"


st.title("NBA prop research", icon=":material/sports_basketball:")
st.caption("Shows how a player has done this season. Past results only: not a prediction and not betting advice.")

# ---- Tonight's games ----
board = scoreboard.ScoreBoard()
games = board.games.get_dict()

if not games:
    st.info("No NBA games on the schedule today. Check back on a game day.", icon=":material/event_busy:")
    st.stop()

game_options = {}
for game in games:
    label = f"{game['awayTeam']['teamTricode']} @ {game['homeTeam']['teamTricode']}"
    game_options[label] = game

# ---- Pickers ----
with st.container(border=True):
    game_col, team_col = st.columns([2, 1], vertical_alignment="bottom")
    with game_col:
        selected_game = st.selectbox("Game", list(game_options))
    picked_game = game_options[selected_game]
    away_team = picked_game["awayTeam"]
    home_team = picked_game["homeTeam"]

    team_options = {
        away_team["teamName"]: away_team["teamId"],
        home_team["teamName"]: home_team["teamId"],
    }
    with team_col:
        selected_team = st.segmented_control(
            "Team",
            list(team_options),
            default=away_team["teamName"],
            required=True,
            width="stretch",
        )
    team_id = team_options[selected_team]

    with st.spinner("Loading roster..."):
        roster = today.get_roster(team_id, SEASON)
    player_options = {}
    for index, row in roster.iterrows():
        player_options[row["PLAYER"]] = row["PLAYER_ID"]

    player_col, stat_col, line_col = st.columns([2, 1, 1], vertical_alignment="bottom")
    with player_col:
        selected_player = st.selectbox("Player", list(player_options))
    with stat_col:
        selected_stat = st.selectbox("Stat", STATS)
    with line_col:
        line = st.number_input("Line", min_value=0.0, value=20.5, step=0.5, format="%.1f")

player_id = player_options[selected_player]

with st.spinner("Loading game log..."):
    gamelog = today.get_game(player_id, SEASON)

# ---- Matchup and player card ----
with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
    st.image(headshot_url(player_id), width=140, alt=f"{selected_player} headshot")
    with st.container(gap="small"):
        st.header(selected_player)
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.image(logo_url(away_team["teamId"]), width=36, alt=f"{away_team['teamName']} logo")
            st.markdown(f"**{away_team['teamTricode']}** @ **{home_team['teamTricode']}**")
            st.image(logo_url(home_team["teamId"]), width=36, alt=f"{home_team['teamName']} logo")
        st.caption(f"{SEASON} season · {len(gamelog)} games played")

if gamelog.empty:
    st.warning("No games played yet this season for this player.", icon=":material/info:")
    st.stop()

# ---- Key numbers ----
num_hits, total_games, hit_percentage = today.calc_hit_rate(gamelog, selected_stat, line)
season_avg = gamelog[selected_stat].mean()
last5_avg = gamelog.head(5)[selected_stat].mean()

with st.grid(4):
    st.metric("Hit rate", f"{hit_percentage:.1f}%", border=True,
              help=f"Share of games with {selected_stat} at or over {line}")
    st.metric("Games at or over line", f"{num_hits} / {total_games}", border=True)
    st.metric("Season average", f"{season_avg:.1f}", border=True)
    st.metric("Last 5 average", f"{last5_avg:.1f}", border=True)

# ---- Details ----
trend_tab, averages_tab, lines_tab, log_tab = st.tabs([
    ":material/show_chart: Trend",
    ":material/functions: Averages",
    ":material/tune: Line comparison",
    ":material/table_rows: Game log",
])

with trend_tab:
    chart_data = gamelog.head(20).iloc[::-1].copy()
    chart_data["GAME_DATE"] = pd.to_datetime(chart_data["GAME_DATE"], format="%b %d, %Y")
    chart_data["Line"] = line
    st.line_chart(
        chart_data,
        x="GAME_DATE",
        y=[selected_stat, "Line"],
        x_label="Game date",
        y_label=selected_stat,
        alt=f"{selected_player}'s {selected_stat} in the last 20 games compared with the {line} line",
    )
    st.caption("Last 20 games, oldest on the left. The flat line is the line you entered.")

with averages_tab:
    st.dataframe(
        today.averages_table(gamelog, selected_stat),
        hide_index=True,
        column_config={
            "GAMES": st.column_config.NumberColumn("Last N games"),
            "AVG": st.column_config.NumberColumn(f"Average {selected_stat}", format="%.1f"),
        },
        alt=f"{selected_player}'s average {selected_stat} over the last 5, 10, 15, and 20 games",
    )

with lines_tab:
    st.dataframe(
        today.lines_table(gamelog, selected_stat, line),
        hide_index=True,
        column_config={
            "LINE": st.column_config.NumberColumn("Line", format="%.1f"),
            "HIT %": st.column_config.ProgressColumn(
                "Hit rate", min_value=0, max_value=100, format="%.1f%%"
            ),
        },
        alt=f"How {selected_player}'s {selected_stat} hit rate changes as the line moves",
    )

with log_tab:
    st.dataframe(
        gamelog[["GAME_DATE", "MATCHUP", "WL", "MIN", selected_stat]],
        hide_index=True,
        column_config={
            "GAME_DATE": "Date",
            "MATCHUP": "Matchup",
            "WL": "Result",
            "MIN": "Minutes",
        },
        alt=f"{selected_player}'s game-by-game {selected_stat} this season",
    )
