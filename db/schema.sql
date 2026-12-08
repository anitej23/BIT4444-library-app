CREATE DATABASE IF NOT EXISTS basketball_league
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE basketball_league;

CREATE TABLE IF NOT EXISTS seasons (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    start_date VARCHAR(10) NOT NULL,
    end_date VARCHAR(10) NOT NULL,
    playable_days TEXT NOT NULL,
    game_times TEXT NOT NULL,
    venues TEXT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'setup'
        CHECK (status IN ('setup', 'schedule_ready', 'active', 'regular_closed', 'completed')),
    roster_locked INT NOT NULL DEFAULT 0,
    schedule_published INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS teams (
    id INT NOT NULL AUTO_INCREMENT,
    season_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_teams_id_season (id, season_id),
    UNIQUE KEY uq_teams_season_name (season_id, name),
    KEY idx_teams_season (season_id),
    CONSTRAINT fk_teams_season
        FOREIGN KEY (season_id) REFERENCES seasons(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS players (
    id INT NOT NULL AUTO_INCREMENT,
    season_id INT NOT NULL,
    team_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    jersey_number VARCHAR(50) NOT NULL DEFAULT '',
    PRIMARY KEY (id),
    KEY idx_players_season_team (season_id, team_id),
    CONSTRAINT fk_players_season
        FOREIGN KEY (season_id) REFERENCES seasons(id) ON DELETE CASCADE,
    CONSTRAINT fk_players_team_season
        FOREIGN KEY (team_id, season_id) REFERENCES teams(id, season_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS games (
    id INT NOT NULL AUTO_INCREMENT,
    season_id INT NOT NULL,
    phase VARCHAR(16) NOT NULL
        CHECK (phase IN ('regular', 'playoff')),
    round_number INT,
    match_number INT,
    round_label VARCHAR(100) NOT NULL DEFAULT '',
    team1_id INT,
    team2_id INT,
    game_date VARCHAR(10),
    game_time VARCHAR(5),
    venue VARCHAR(255) NOT NULL DEFAULT '',
    status VARCHAR(32) NOT NULL DEFAULT 'scheduled'
        CHECK (status IN ('waiting', 'bye', 'needs_schedule', 'scheduled', 'postponed', 'canceled', 'completed')),
    score1 INT,
    score2 INT,
    winner_team_id INT,
    next_game_id INT,
    next_slot INT
        CHECK (next_slot IN (1, 2)),
    PRIMARY KEY (id),
    KEY idx_games_season_phase_date (season_id, phase, game_date, game_time),
    CONSTRAINT fk_games_season
        FOREIGN KEY (season_id) REFERENCES seasons(id) ON DELETE CASCADE,
    CONSTRAINT fk_games_next_game
        FOREIGN KEY (next_game_id) REFERENCES games(id) ON DELETE SET NULL,
    CONSTRAINT fk_games_team1_season
        FOREIGN KEY (team1_id, season_id) REFERENCES teams(id, season_id),
    CONSTRAINT fk_games_team2_season
        FOREIGN KEY (team2_id, season_id) REFERENCES teams(id, season_id),
    CONSTRAINT fk_games_winner_season
        FOREIGN KEY (winner_team_id, season_id) REFERENCES teams(id, season_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS game_stats (
    game_id INT NOT NULL,
    player_id INT NOT NULL,
    points INT NOT NULL CHECK (points >= 0),
    turnovers INT NOT NULL CHECK (turnovers >= 0),
    threes_made INT NOT NULL CHECK (threes_made >= 0),
    threes_attempted INT NOT NULL,
    CONSTRAINT chk_game_stats_threes_attempted
        CHECK (threes_attempted >= threes_made),
    PRIMARY KEY (game_id, player_id),
    KEY idx_game_stats_player (player_id),
    CONSTRAINT fk_game_stats_game
        FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,
    CONSTRAINT fk_game_stats_player
        FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS seed_overrides (
    season_id INT NOT NULL,
    team_id INT NOT NULL,
    seed_order INT NOT NULL,
    PRIMARY KEY (season_id, team_id),
    UNIQUE KEY uq_seed_overrides_season_order (season_id, seed_order),
    CONSTRAINT fk_seed_overrides_season
        FOREIGN KEY (season_id) REFERENCES seasons(id) ON DELETE CASCADE,
    CONSTRAINT fk_seed_overrides_team
        FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
) ENGINE=InnoDB;
