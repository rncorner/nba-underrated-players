import pandas as pd
import streamlit as st
import sqlite3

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


# ---- Data loading: read the database that pipeline.py builds ----
# The app never calls the NBA API itself (stats.nba.com blocks cloud servers).
DB_PATH = "data/nba.db"


@st.cache_data(ttl=600, show_spinner=False)
def load_tonights_games():
    conn = sqlite3.connect(DB_PATH)
    table = pd.read_sql("SELECT * FROM games", conn)
    conn.close()
    # Rebuild the same nested shape the live scoreboard used, so the rest of the app is unchanged
    games = []
    for index, row in table.iterrows():
        games.append({
            "awayTeam": {"teamTricode": row["AWAY"], "teamId": int(row["AWAY_ID"]), "teamName": row["AWAY_NAME"]},
            "homeTeam": {"teamTricode": row["HOME"], "teamId": int(row["HOME_ID"]), "teamName": row["HOME_NAME"]},
        })
    return games


@st.cache_data(ttl=600, show_spinner=False)
def load_updated_at():
    conn = sqlite3.connect(DB_PATH)
    updated = pd.read_sql("SELECT UPDATED_AT FROM meta", conn)["UPDATED_AT"].iloc[0]
    conn.close()
    return updated


@st.cache_data(ttl=600, show_spinner=False)
def load_roster(team_id, season):
    conn = sqlite3.connect(DB_PATH)
    roster = pd.read_sql("SELECT * FROM rosters WHERE TeamID = ?", conn, params=(team_id,))
    conn.close()
    return roster


@st.cache_data(ttl=600, show_spinner=False)
def load_game_log(player_id, season):
    conn = sqlite3.connect(DB_PATH)
    # ORDER BY rowid keeps the saved order: newest game first, like the NBA API
    gamelog = pd.read_sql(
        "SELECT * FROM gamelogs WHERE PLAYER_ID = ? ORDER BY rowid", conn, params=(int(player_id),)
    )
    conn.close()
    return gamelog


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
    st.header("NBA prop research", icon=":material/sports_basketball:")
    st.caption("Pick a matchup, a player, and a prop line.")
    st.subheader("Matchup", icon=":material/stadium:")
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

    st.subheader("Prop", icon=":material/tune:")
    selected_stat = st.selectbox("Stat", STATS)
    line = st.number_input("Line", min_value=0.0, value=20.5, step=0.5, format="%.1f")
    st.caption(DISCLAIMER)
    st.caption(f"Data updated {load_updated_at()}")

player_id = player_options[selected_player]

with st.spinner("Loading game log..."):
    gamelog = load_game_log(player_id, SEASON)

# ---- Player header card ----
with st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center", gap="large"):
        st.image(headshot_url(player_id), width=170, alt=f"{selected_player} headshot")
        with st.container(gap="small"):
            st.title(selected_player)
            with st.container(horizontal=True, gap="small"):
                st.badge(selected_team, icon=":material/groups:", color="gray")
                st.badge(f"{selected_stat} · line {line}", icon=":material/target:", color="orange")
                st.badge(f"{SEASON} · {len(gamelog)} games", icon=":material/calendar_month:", color="gray")
            st.caption(DISCLAIMER)
        st.space("stretch")
        with st.container(horizontal=True, vertical_alignment="center", gap="small", width="content"):
            st.image(logo_url(away_team["teamId"]), width=56, alt=f"{away_team['teamName']} logo")
            st.markdown(f"### {away_team['teamTricode']} @ {home_team['teamTricode']}")
            st.image(logo_url(home_team["teamId"]), width=56, alt=f"{home_team['teamName']} logo")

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
MISS_COLOR_SOFT = "#475569" if is_dark else "#CBD5E1"  # neutral bars in the line ladder
# Turn off the white outline ECharts draws around text by default
# Slate gray that is readable on both the light and the dark background.
# (st.context.theme can report the wrong mode on first load, so text colors don't depend on it.)
MUTED_TEXT = "#64748B"
# Chart text with no white outline. No "color" here, so Streamlit's chart theme
# picks light or dark text for the axis labels and legend.
NO_OUTLINE = {"textBorderWidth": 0, "textBorderColor": "transparent", "textShadowBlur": 0}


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
              icon=":material/percent:",
              chart_data=rolling_hit_rate, chart_type="line",
              help=(f"Share of games with {selected_stat} at or over {line}. "
                    "The sparkline is the hit rate over each rolling 5-game window, oldest to newest."))
    st.metric("Games at or over line", f"{num_hits} / {total_games}", border=True, height="stretch",
              icon=":material/check_circle:")
    st.metric("Season average", f"{season_avg:.1f}", border=True, height="stretch",
              icon=":material/insights:")
    st.metric("Last 5 average", f"{last5_avg:.1f}", delta=round(last5_avg - season_avg, 1),
              icon=":material/trending_up:",
              delta_description="vs season", border=True, height="stretch",
              chart_data=recent_values, chart_type="bar")

# ---- Last 20 games: form strip + chart ----
with st.container(border=True):
    st.subheader("Last 20 games", icon=":material/bar_chart:")
    st.caption(f"{selected_stat} each game compared with your line of {line}.")
    recent = gamelog.head(20).iloc[::-1].copy()
    recent["GAME"] = recent["MATCHUP"].str[4:].str.replace("vs.", "vs") + "\n" + recent["DATE"].dt.strftime("%b %-d")
    recent["At or over line"] = recent[selected_stat].where(recent[selected_stat] >= line)
    recent["Under line"] = recent[selected_stat].where(recent[selected_stat] < line)
    chart_df = recent[["GAME", "At or over line", "Under line"]]

    dots = []
    for value in recent[selected_stat]:
        if value >= line:
            dots.append("🟢")
        else:
            dots.append("🔴")
    st.markdown(" ".join(dots))
    st.caption(
        f"Form, oldest to newest: green = at or over {line}, red = under. "
        f"{(recent[selected_stat] >= line).sum()} of {len(recent)} at or over."
    )

    st.echarts_chart(
        {
            "animationDuration": 300,
            "textStyle": NO_OUTLINE,
            "legend": {
                "top": 0,
                "icon": "roundRect",
                "itemGap": 24,
                "textStyle": {"fontSize": 13, **NO_OUTLINE},
            },
            "grid": {"top": 48, "left": 48, "right": 24, "bottom": 72},
            "dataZoom": [
                {"type": "inside"},
                {"type": "slider", "height": 18, "bottom": 4, "showDetail": True,
                 "borderColor": "transparent",
                 "textStyle": {"fontSize": 12, "fontWeight": 600, "color": MUTED_TEXT, **NO_OUTLINE}},
            ],
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "dataset": {"source": chart_df},
            "xAxis": {
                "type": "category",
                "axisTick": {"show": False},
                "axisLabel": {"fontSize": 13, "lineHeight": 18, "margin": 14, "hideOverlap": True, **NO_OUTLINE},
            },
            "yAxis": {
                "type": "value",
                "name": selected_stat,
                "nameTextStyle": {"fontSize": 13, "fontWeight": 600, "align": "right", **NO_OUTLINE},
                "axisLabel": {"fontSize": 12, **NO_OUTLINE},
                "splitLine": {"lineStyle": {"type": "dashed", "opacity": 0.5}},
            },
            "series": [
                {
                    "type": "bar",
                    "name": "At or over line",
                    "stack": "games",
                    "encode": {"x": "GAME", "y": "At or over line"},
                    "barMaxWidth": 36,
                    "itemStyle": {"color": HIT_COLOR},
                    "markLine": {
                        "symbol": "none",
                        "label": {
                            "formatter": "{b}",
                            "fontSize": 12,
                            "fontWeight": 600,
                            "color": "inherit",  # same color as its line
                            **NO_OUTLINE,
                        },
                        "data": [
                            {"yAxis": line, "name": f"Line {line}",
                             "label": {"position": "insideEndTop"},
                             "lineStyle": {"color": LINE_COLOR, "type": "dashed", "width": 2}},
                            {"yAxis": round(season_avg, 1), "name": f"Season avg {season_avg:.1f}",
                             "label": {"position": "insideStartTop"},
                             "lineStyle": {"color": MUTED_TEXT, "type": "dotted", "width": 2}},
                        ],
                    },
                },
                {
                    "type": "bar",
                    "name": "Under line",
                    "stack": "games",
                    "encode": {"x": "GAME", "y": "Under line"},
                    "barMaxWidth": 36,
                    "itemStyle": {"color": MISS_COLOR},
                },
            ],
        },
        height=420,
        alt=f"{selected_player}'s {selected_stat} in each of the last 20 games, split into games at or over the {line} line and games under it, with a zoom slider to focus on a range of games",
    )
    st.caption("Dashed line: your line. Dotted line: season average. Drag the slider or scroll on the chart to zoom.")

# ---- Averages + line ladder, side by side ----
averages_col, ladder_col = st.columns(2)

with averages_col:
    with st.container(border=True, height="stretch"):
        st.subheader("Recent averages", icon=":material/functions:")
        st.caption("Average over recent stretches, compared with your line.")
        averages = today.averages_table(gamelog, selected_stat).drop_duplicates("GAMES")
        with st.grid(2):
            for index, row in averages.iterrows():
                st.metric(
                    f"Last {int(row['GAMES'])} games",
                    f"{row['AVG']:.1f}",
                    delta=round(row["AVG"] - line, 1),
                    delta_description="vs line",
                    border=True,
                )

with ladder_col:
    with st.container(border=True, height="stretch"):
        st.subheader("Hit rate at nearby lines", icon=":material/tune:")
        st.caption("How often the player cleared lines around yours this season.")
        ladder = today.lines_table(gamelog, selected_stat, line)
        bars = []
        for index, row in ladder.iterrows():
            color = LINE_COLOR if row["LINE"] == line else MISS_COLOR_SOFT
            bars.append({"value": float(row["HIT %"]), "itemStyle": {"color": color}})
        st.echarts_chart(
            {
                "animationDuration": 300,
                "textStyle": NO_OUTLINE,
                "grid": {"top": 8, "left": 84, "right": 56, "bottom": 28},
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "xAxis": {
                    "type": "value",
                    "max": 100,
                    "axisLabel": {"formatter": "{value}%", "fontSize": 12, **NO_OUTLINE},
                    "splitLine": {"lineStyle": {"type": "dashed", "opacity": 0.5}},
                },
                "yAxis": {
                    "type": "category",
                    "inverse": True,
                    "axisTick": {"show": False},
                    "axisLabel": {"fontSize": 13, "fontWeight": 600, **NO_OUTLINE},
                    "data": [f"Line {value:.1f}" for value in ladder["LINE"]],
                },
                "series": [
                    {
                        "type": "bar",
                        "name": "Hit rate",
                        "data": bars,
                        "barWidth": "55%",
                        "label": {
                            "show": True,
                            "position": "right",
                            "formatter": "{c}%",
                            "fontSize": 13,
                            "fontWeight": 600,
                            "color": MUTED_TEXT,
                            **NO_OUTLINE,
                        },
                    }
                ],
            },
            height=300,
            alt=f"{selected_player}'s {selected_stat} hit rate at five lines around {line}; your line is highlighted",
        )
        st.caption(f"Your line ({line}) is highlighted. Lower lines are easier to clear.")

# ---- Recent games as cards ----
with st.container(border=True):
    st.subheader("Recent games", icon=":material/sports_basketball:")
    st.caption(f"Last 10 games, newest first. The arrow shows how far each game landed from {line}.")
    with st.grid("auto", min_column_width=170):
        for index, game in gamelog.head(10).iterrows():
            st.metric(
                f"{game['DATE']:%b %d} · {game['MATCHUP'][4:]} · {game['WL']}",
                f"{game[selected_stat]:.0f} {selected_stat}",
                delta=round(game["VS_LINE"], 1),
                delta_description="vs line",
                border=True,
            )

    with st.expander("Full season game log", icon=":material/table_rows:"):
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
