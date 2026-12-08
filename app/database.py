import sqlite3
from pathlib import Path

from flask import current_app, g


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS seasons (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    playable_days TEXT NOT NULL,
    game_times TEXT NOT NULL,
    venues TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'setup'
        CHECK (status IN ('setup', 'schedule_ready', 'active', 'regular_closed', 'completed')),
    roster_locked INTEGER NOT NULL DEFAULT 0,
    schedule_published INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY,
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    UNIQUE (id, season_id),
    UNIQUE (season_id, name)
);

CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY,
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    team_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    jersey_number TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (team_id, season_id) REFERENCES teams(id, season_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    phase TEXT NOT NULL CHECK (phase IN ('regular', 'playoff')),
    round_number INTEGER,
    match_number INTEGER,
    round_label TEXT NOT NULL DEFAULT '',
    team1_id INTEGER,
    team2_id INTEGER,
    game_date TEXT,
    game_time TEXT,
    venue TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('waiting', 'bye', 'needs_schedule', 'scheduled', 'postponed', 'canceled', 'completed')),
    score1 INTEGER,
    score2 INTEGER,
    winner_team_id INTEGER,
    next_game_id INTEGER REFERENCES games(id) ON DELETE SET NULL,
    next_slot INTEGER CHECK (next_slot IN (1, 2)),
    FOREIGN KEY (team1_id, season_id) REFERENCES teams(id, season_id),
    FOREIGN KEY (team2_id, season_id) REFERENCES teams(id, season_id),
    FOREIGN KEY (winner_team_id, season_id) REFERENCES teams(id, season_id)
);

CREATE TABLE IF NOT EXISTS game_stats (
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    points INTEGER NOT NULL CHECK (points >= 0),
    turnovers INTEGER NOT NULL CHECK (turnovers >= 0),
    threes_made INTEGER NOT NULL CHECK (threes_made >= 0),
    threes_attempted INTEGER NOT NULL CHECK (threes_attempted >= threes_made),
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS seed_overrides (
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    seed_order INTEGER NOT NULL,
    PRIMARY KEY (season_id, team_id),
    UNIQUE (season_id, seed_order)
);

CREATE INDEX IF NOT EXISTS idx_teams_season ON teams(season_id);
CREATE INDEX IF NOT EXISTS idx_players_season_team ON players(season_id, team_id);
CREATE INDEX IF NOT EXISTS idx_games_season_phase_date ON games(season_id, phase, game_date, game_time);
CREATE INDEX IF NOT EXISTS idx_game_stats_player ON game_stats(player_id);
"""


def get_db():
    if "database" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE_PATH"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.database = connection
    return g.database


def close_db(_error=None):
    connection = g.pop("database", None)
    if connection is not None:
        if _error is None:
            connection.commit()
        else:
            connection.rollback()
        connection.close()


def init_db():
    database_path = Path(current_app.config["DATABASE_PATH"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    try:
        connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()
