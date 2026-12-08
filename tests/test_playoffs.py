import os
import tempfile
import unittest

_IMPORT_DATABASE = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", f"{_IMPORT_DATABASE.name}/import.sqlite3")

from app import create_app
from app.database import get_db
from app.league_service import advance_playoff_winner, create_playoff_bracket


class PlayoffBracketTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-key",
            "DATABASE_PATH": f"{self.temp_dir.name}/league.sqlite3",
        })

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_five_qualifiers_create_standard_bracket_with_three_byes(self):
        with self.app.app_context():
            connection = get_db()
            connection.execute(
                """
                INSERT INTO seasons (
                    name, start_date, end_date, playable_days, game_times, venues, status
                ) VALUES ('Finals', '2026-01-01', '2026-02-01', '[]', '[]', '[]', 'regular_closed')
                """
            )
            for name in ("One", "Two", "Three", "Four", "Five"):
                connection.execute(
                    "INSERT INTO teams (season_id, name) VALUES (1, ?)",
                    (name,),
                )
            teams = connection.execute(
                "SELECT id FROM teams WHERE season_id = 1 ORDER BY id"
            ).fetchall()
            connection.executemany(
                "INSERT INTO seed_overrides (season_id, team_id, seed_order) VALUES (1, ?, ?)",
                [(team["id"], index) for index, team in enumerate(teams, start=1)],
            )

            self.assertEqual(create_playoff_bracket(connection, 1), 5)
            first_round = connection.execute(
                """
                SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'
                  AND round_number = 1 ORDER BY match_number
                """
            ).fetchall()
            self.assertEqual(len(first_round), 4)
            self.assertEqual(sum(game["status"] == "bye" for game in first_round), 3)
            self.assertEqual(first_round[1]["status"], "needs_schedule")
            self.assertEqual(first_round[1]["round_label"], "Play-in")

            semifinal = connection.execute(
                """
                SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'
                  AND round_number = 2 AND match_number = 1
                """
            ).fetchone()
            self.assertIsNotNone(semifinal["team1_id"])
            self.assertIsNone(semifinal["team2_id"])

            advance_playoff_winner(
                connection,
                first_round[1]["id"],
                first_round[1]["team1_id"],
            )
            semifinal = connection.execute(
                "SELECT * FROM games WHERE id = ?",
                (semifinal["id"],),
            ).fetchone()
            self.assertEqual(semifinal["status"], "needs_schedule")
            self.assertIsNotNone(semifinal["team2_id"])

            advance_playoff_winner(
                connection,
                semifinal["id"],
                semifinal["team1_id"],
            )
            final = connection.execute(
                """
                SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'
                  AND round_number = 3
                """
            ).fetchone()
            self.assertEqual(final["status"], "waiting")
            self.assertIsNotNone(final["team1_id"])

            other_semifinal = connection.execute(
                """
                SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'
                  AND round_number = 2 AND match_number = 2
                """
            ).fetchone()
            advance_playoff_winner(
                connection,
                other_semifinal["id"],
                other_semifinal["team1_id"],
            )
            final = connection.execute(
                "SELECT * FROM games WHERE id = ?",
                (final["id"],),
            ).fetchone()
            self.assertEqual(final["status"], "needs_schedule")
            self.assertIsNotNone(final["team2_id"])

            advance_playoff_winner(connection, final["id"], final["team1_id"])
            season_status = connection.execute(
                "SELECT status FROM seasons WHERE id = 1"
            ).fetchone()["status"]
            self.assertEqual(season_status, "completed")

    def test_eight_qualifier_pairings_follow_fixed_seed_order(self):
        with self.app.app_context():
            connection = get_db()
            season_id = connection.execute(
                """
                INSERT INTO seasons (
                    name, start_date, end_date, playable_days, game_times, venues, status
                ) VALUES ('Eight Team Finals', '2026-01-01', '2026-02-01',
                          '[]', '[]', '[]', 'regular_closed')
                """
            ).lastrowid
            for name in ("One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"):
                connection.execute(
                    "INSERT INTO teams (season_id, name) VALUES (?, ?)",
                    (season_id, name),
                )
            teams = connection.execute(
                "SELECT id, name FROM teams WHERE season_id = ? ORDER BY id",
                (season_id,),
            ).fetchall()
            connection.executemany(
                "INSERT INTO seed_overrides (season_id, team_id, seed_order) VALUES (?, ?, ?)",
                [
                    (season_id, team["id"], index)
                    for index, team in enumerate(teams, start=1)
                ],
            )

            self.assertEqual(create_playoff_bracket(connection, season_id), 8)
            games = connection.execute(
                """
                SELECT g.*, first.name AS first_name, second.name AS second_name
                FROM games g
                JOIN teams first ON first.id = g.team1_id
                JOIN teams second ON second.id = g.team2_id
                WHERE g.season_id = ? AND g.phase = 'playoff' AND g.round_number = 1
                ORDER BY g.match_number
                """,
                (season_id,),
            ).fetchall()
            self.assertEqual(
                [(game["first_name"], game["second_name"]) for game in games],
                [("One", "Eight"), ("Four", "Five"), ("Two", "Seven"), ("Three", "Six")],
            )


if __name__ == "__main__":
    unittest.main()
