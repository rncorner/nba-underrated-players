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


DISCLAIMER = "Past results only: not a prediction and not betting advice."


# ---- Cached data loading (wrappers, so today.py stays unchanged) ----
@st.cache_data(ttl=60, show_spinner=False)
def load_tonights_games():
    return scoreboard.ScoreBoard().games.get_dict()


@st.cache_data(ttl=600, show_spinner=False)
def load_roster(team_id, season):
    return today.get_roster(team_id, season)


@st.cache_data(ttl=600, show_spinner=False)
def load_game_log(player_id, season):
    return today.get_game(player_id, season)


# ---- Tonight's games ----
games = load_tonights_games()

if not games:
    st.title("NBA prop research", icon=":material/sports_basketball:")
    st.caption(DISCLAIMER)
    st.info("No NBA games on the schedule today. Check back on a game day.", icon=":material/event_busy:")
    st.stop()

game_options = {}
for game in games:
    label = f"{game['awayTeam']['teamTricode']} @ {game['homeTeam']['teamTricode']}"
    game_options[label] = game

# ---- Controls (sidebar) ----
with st.sidebar:
    st.header("Analyze", icon=":material/sports_basketball:")
    selected_game = st.selectbox("Game", list(game_options))
    picked_game = game_options[selected_game]
    away_team = picked_game["awayTeam"]
    home_team = picked_game["homeTeam"]

    team_options = {
        away_team["teamName"]: away_team["teamId"],
        home_team["teamName"]: home_team["teamId"],
    }
    selected_team = st.segmented_control(
        "Team",
        list(team_options),
        default=away_team["teamName"],
        required=True,
        width="stretch",
    )
    team_id = team_options[selected_team]

    with st.spinner("Loading roster..."):
        roster = load_roster(team_id, SEASON)
    player_options = {}
    for index, row in roster.iterrows():
        player_options[row["PLAYER"]] = row["PLAYER_ID"]
    selected_player = st.selectbox("Player", list(player_options))

    st.divider()
    selected_stat = st.selectbox("Stat", STATS)
    line = st.number_input("Line", min_value=0.0, value=20.5, step=0.5, format="%.1f")
    st.caption(DISCLAIMER)

player_id = player_options[selected_player]

with st.spinner("Loading game log..."):
    gamelog = load_game_log(player_id, SEASON)

# ---- Matchup and player card ----
with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
    st.image(headshot_url(player_id), width=140, alt=f"{selected_player} headshot")
    with st.container(gap="small"):
        st.header(selected_player)
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.image(logo_url(away_team["teamId"]), width=36, alt=f"{away_team['teamName']} logo")
            st.markdown(f"**{away_team['teamTricode']}** @ **{home_team['teamTricode']}**")
            st.image(logo_url(home_team["teamId"]), width=36, alt=f"{home_team['teamName']} logo")
        st.caption(f"{SEASON} season · {len(gamelog)} games played · {DISCLAIMER}")

if gamelog.empty:
    st.warning("No games played yet this season for this player.", icon=":material/info:")
    st.stop()

# ---- Shared prep for the chart and tables ----
# ECharts bar/line colors are set per series, so they need a light/dark choice here.
# Table cell backgrounds are translucent and read correctly on either theme.
is_dark = st.context.theme.type == "dark"
HIT_COLOR = "#34D399" if is_dark else "#059669"
MISS_COLOR = "#F87171" if is_dark else "#DC2626"  # red, to match the form strip dots
LINE_COLOR = "#FB923C" if is_dark else "#C2410C"
GOOD_BG = "background-color: rgba(16, 185, 129, 0.18)"
BAD_BG = "background-color: rgba(239, 68, 68, 0.15)"
PICKED_BG = "background-color: rgba(234, 88, 12, 0.18)"


def color_plus_minus(value):
    if value >= 0:
        return GOOD_BG
    return BAD_BG


def color_result(value):
    if value == "Over":
        return GOOD_BG
    return BAD_BG


gamelog = gamelog.copy()
gamelog["DATE"] = pd.to_datetime(gamelog["GAME_DATE"], format="%b %d, %Y")
gamelog["VS_LINE"] = gamelog[selected_stat] - line
gamelog["OVER"] = gamelog["VS_LINE"].apply(lambda diff: "Over" if diff >= 0 else "Under")

# ---- Key numbers ----
num_hits, total_games, hit_percentage = today.calc_hit_rate(gamelog, selected_stat, line)
season_avg = gamelog[selected_stat].mean()
last5_avg = gamelog.head(5)[selected_stat].mean()
recent_values = gamelog.head(10)[selected_stat].iloc[::-1].tolist()

# Rolling 5-game hit rate, oldest to newest (gamelog itself is newest first)
hits_oldest_first = (gamelog["OVER"] == "Over").iloc[::-1]
rolling_hit_rate = (hits_oldest_first.rolling(5, min_periods=1).mean() * 100).round(1).tolist()

with st.grid(4):
    st.metric("Hit rate", f"{hit_percentage:.1f}%", border=True, height="stretch",
              chart_data=rolling_hit_rate, chart_type="line",
              help=(f"Share of games with {selected_stat} at or over {line}. "
                    "The sparkline is the hit rate over each rolling 5-game window, oldest to newest."))
    st.metric("Games at or over line", f"{num_hits} / {total_games}", border=True, height="stretch")
    st.metric("Season average", f"{season_avg:.1f}", border=True, height="stretch")
    st.metric("Last 5 average", f"{last5_avg:.1f}", delta=round(last5_avg - season_avg, 1),
              delta_description="vs season", border=True, height="stretch",
              chart_data=recent_values, chart_type="bar")

# ---- Details ----
trend_tab, averages_tab, lines_tab, log_tab = st.tabs([
    ":material/bar_chart: Last 20 games",
    ":material/functions: Averages",
    ":material/tune: Line comparison",
    ":material/table_rows: Game log",
])

with trend_tab:
    recent = gamelog.head(20).iloc[::-1].copy()
    recent["GAME"] = recent["DATE"].dt.strftime("%b %d") + "\n" + recent["MATCHUP"].str[4:]
    recent["At or over line"] = recent[selected_stat].where(recent[selected_stat] >= line)
    recent["Under line"] = recent[selected_stat].where(recent[selected_stat] < line)
    chart_df = recent[["GAME", "At or over line", "Under line"]]

    dots = []
    for value in recent[selected_stat]:
        if value >= line:
            dots.append(":green_circle:")
        else:
            dots.append(":red_circle:")
    st.markdown(" ".join(dots))
    st.caption(
        f"Form, oldest to newest: green = at or over {line}, red = under. "
        f"{(recent[selected_stat] >= line).sum()} of {len(recent)} at or over."
    )

    st.echarts_chart(
        {
            "animationDuration": 300,
            "legend": {"top": 0},
            "grid": {"bottom": 60},
            "dataZoom": [
                {"type": "inside"},
                {"type": "slider", "height": 20, "bottom": 0},
            ],
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "dataset": {"source": chart_df},
            "xAxis": {"type": "category", "axisTick": {"show": False}},
            "yAxis": {"type": "value", "name": selected_stat},
            "series": [
                {
                    "type": "bar",
                    "name": "At or over line",
                    "stack": "games",
                    "encode": {"x": "GAME", "y": "At or over line"},
                    "itemStyle": {"color": HIT_COLOR},
                    "markLine": {
                        "symbol": "none",
                        "label": {"formatter": "{b}", "position": "insideEndTop"},
                        "data": [
                            {"yAxis": line, "name": f"Line {line}",
                             "lineStyle": {"color": LINE_COLOR, "type": "dashed", "width": 2}},
                            {"yAxis": round(season_avg, 1), "name": f"Season avg {season_avg:.1f}",
                             "lineStyle": {"type": "dotted"}},
                        ],
                    },
                },
                {
                    "type": "bar",
                    "name": "Under line",
                    "stack": "games",
                    "encode": {"x": "GAME", "y": "Under line"},
                    "itemStyle": {"color": MISS_COLOR},
                },
            ],
        },
        height=420,
        alt=f"{selected_player}'s {selected_stat} in each of the last 20 games, split into games at or over the {line} line and games under it, with a zoom slider to focus on a range of games",
    )
    st.caption("Oldest game on the left. Dashed line: your line. Dotted line: season average. Drag the slider or scroll on the chart to zoom.")

with averages_tab:
    averages = today.averages_table(gamelog, selected_stat)
    averages["VS_LINE"] = averages["AVG"] - line
    st.dataframe(
        averages.style.map(color_plus_minus, subset=["VS_LINE"]),
        hide_index=True,
        column_config={
            "GAMES": st.column_config.NumberColumn("Last N games", format="%d games"),
            "AVG": st.column_config.NumberColumn(f"Average {selected_stat}", format="%.1f"),
            "VS_LINE": st.column_config.NumberColumn("Vs. line", format="%+.1f"),
        },
        alt=f"{selected_player}'s average {selected_stat} over the last 5, 10, 15, and 20 games compared with the line",
    )

with lines_tab:
    lines = today.lines_table(gamelog, selected_stat, line)

    def highlight_picked(row):
        if row["LINE"] == line:
            return [PICKED_BG] * len(row)
        return [""] * len(row)

    st.dataframe(
        lines.style.apply(highlight_picked, axis=1),
        hide_index=True,
        column_config={
            "LINE": st.column_config.NumberColumn("Line", format="%.1f"),
            "HIT %": st.column_config.ProgressColumn(
                "Hit rate", min_value=0, max_value=100, format="%.1f%%"
            ),
        },
        alt=f"How {selected_player}'s {selected_stat} hit rate changes as the line moves; your line is highlighted",
    )
    st.caption("Your line is highlighted.")

with log_tab:
    log = gamelog[["DATE", "MATCHUP", "WL", "MIN", selected_stat, "VS_LINE", "OVER"]]
    st.dataframe(
        log.style.map(color_result, subset=["OVER"]).map(color_plus_minus, subset=["VS_LINE"]),
        hide_index=True,
        column_config={
            "DATE": st.column_config.DateColumn("Date", format="MMM D", pinned=True),
            "MATCHUP": "Matchup",
            "WL": "W/L",
            "MIN": st.column_config.NumberColumn("Minutes", format="%d"),
            selected_stat: st.column_config.NumberColumn(selected_stat, format="%d"),
            "VS_LINE": st.column_config.NumberColumn("Vs. line", format="%+.1f"),
            "OVER": "Result",
        },
        alt=f"{selected_player}'s game-by-game {selected_stat} this season, with each game marked over or under the line",
    )
