USE basketball_league;

INSERT INTO seasons (
    id, name, start_date, end_date, playable_days, game_times, venues,
    status, roster_locked, schedule_published
) VALUES (
    1, 'Winter 2026', '2026-01-10', '2026-05-30',
    '[0,2,5]', '["18:00","19:30"]', '["Community Center","North Gym"]',
    'active', 1, 1
);

INSERT INTO teams (id, season_id, name) VALUES
    (1, 1, 'Downtown Dribblers'),
    (2, 1, 'Northside Hoopers'),
    (3, 1, 'Eastside Eagles'),
    (4, 1, 'West End Wolves');

INSERT INTO players (id, season_id, team_id, name, jersey_number) VALUES
    (1, 1, 1, 'Alex Carter', '4'),
    (2, 1, 1, 'Jordan Lee', '7'),
    (3, 1, 1, 'Casey Morgan', '11'),
    (4, 1, 1, 'Riley Brooks', '23'),
    (5, 1, 1, 'Taylor Reed', '30'),
    (6, 1, 2, 'Morgan Hayes', '2'),
    (7, 1, 2, 'Jamie Cole', '8'),
    (8, 1, 2, 'Avery Price', '13'),
    (9, 1, 2, 'Drew Bennett', '21'),
    (10, 1, 2, 'Quinn Foster', '33'),
    (11, 1, 3, 'Cameron Diaz', '1'),
    (12, 1, 3, 'Parker James', '9'),
    (13, 1, 3, 'Rowan Ellis', '14'),
    (14, 1, 3, 'Skyler Grant', '20'),
    (15, 1, 3, 'Emerson Blake', '25'),
    (16, 1, 4, 'Finley Ross', '3'),
    (17, 1, 4, 'Dakota Perry', '10'),
    (18, 1, 4, 'Reese Murphy', '16'),
    (19, 1, 4, 'Charlie Ward', '24'),
    (20, 1, 4, 'Robin Kelly', '32');

INSERT INTO games (
    id, season_id, phase, round_label, team1_id, team2_id,
    game_date, game_time, venue, status, score1, score2, winner_team_id
) VALUES
    (1, 1, 'regular', '', 1, 2, '2026-01-10', '18:00', 'Community Center', 'completed', 72, 65, 1),
    (2, 1, 'regular', '', 3, 4, '2026-01-12', '18:00', 'North Gym', 'completed', 68, 70, 4),
    (3, 1, 'regular', '', 1, 3, '2026-01-14', '19:30', 'Community Center', 'completed', 80, 74, 1);

INSERT INTO game_stats (
    game_id, player_id, points, turnovers, threes_made, threes_attempted
) VALUES
    (1, 1, 18, 2, 2, 4),
    (1, 2, 15, 1, 1, 3),
    (1, 3, 14, 3, 2, 5),
    (1, 4, 13, 2, 1, 2),
    (1, 5, 12, 1, 0, 1),
    (1, 6, 20, 2, 3, 6),
    (1, 7, 12, 1, 1, 3),
    (1, 8, 11, 3, 1, 4),
    (1, 9, 11, 2, 0, 2),
    (1, 10, 11, 1, 1, 2),
    (2, 11, 14, 2, 1, 3),
    (2, 12, 16, 1, 2, 4),
    (2, 13, 13, 3, 1, 3),
    (2, 14, 12, 2, 0, 1),
    (2, 15, 13, 1, 1, 2),
    (2, 16, 20, 1, 2, 5),
    (2, 17, 15, 2, 1, 3),
    (2, 18, 14, 3, 2, 5),
    (2, 19, 11, 1, 1, 2),
    (2, 20, 10, 2, 0, 1),
    (3, 1, 20, 1, 2, 4),
    (3, 2, 17, 2, 2, 5),
    (3, 3, 16, 3, 1, 3),
    (3, 4, 15, 1, 1, 2),
    (3, 5, 12, 2, 0, 1),
    (3, 11, 18, 2, 2, 5),
    (3, 12, 15, 1, 1, 3),
    (3, 13, 14, 3, 1, 4),
    (3, 14, 14, 2, 2, 5),
    (3, 15, 13, 1, 0, 1);
