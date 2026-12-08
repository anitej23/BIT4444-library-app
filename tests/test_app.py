import os
import re
import tempfile
import unittest

_IMPORT_DATABASE = tempfile.TemporaryDirectory()
os.environ.setdefault("DATABASE_PATH", f"{_IMPORT_DATABASE.name}/import.sqlite3")

from app import create_app
from app.database import get_db


class LeagueAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-key",
            "DATABASE_PATH": f"{self.temp_dir.name}/league.sqlite3",
            "LEAGUE_ADMIN_USERNAME": "commissioner",
            "LEAGUE_ADMIN_PASSWORD": "safe-test-password",
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def _csrf(self, response):
        match = re.search(rb'name="_csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def _sign_in(self):
        response = self.client.get("/admin/login")
        token = self._csrf(response)
        response = self.client.post(
            "/admin/login",
            data={
                "_csrf_token": token,
                "username": "commissioner",
                "password": "safe-test-password",
            },
        )
        self.assertEqual(response.status_code, 302)
        return self._csrf(self.client.get("/admin"))

    def test_admin_routes_require_sign_in(self):
        response = self.client.get("/admin")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.location)

    def test_complete_seed_tie_requires_admin_order_before_bracket_generation(self):
        token = self._sign_in()
        with self.app.app_context():
            connection = get_db()
            connection.execute(
                """
                INSERT INTO seasons (
                    name, start_date, end_date, playable_days, game_times, venues,
                    status, schedule_published
                ) VALUES ('Finals', '2026-01-01', '2026-02-01', '[]', '[]', '[]',
                          'regular_closed', 1)
                """
            )
            connection.execute("INSERT INTO teams (season_id, name) VALUES (1, 'North')")
            connection.execute("INSERT INTO teams (season_id, name) VALUES (1, 'South')")

        response = self.client.get("/admin/seasons/1/playoffs")
        self.assertIn(b"Resolve tied seeds", response.data)
        token = self._csrf(response)
        self.client.post(
            "/admin/seasons/1/playoffs/seeds",
            data={
                "_csrf_token": token,
                "seed_1": "1",
                "seed_2": "1",
            },
        )
        with self.app.app_context():
            self.assertEqual(get_db().execute(
                "SELECT COUNT(*) AS count FROM games WHERE season_id = 1"
            ).fetchone()["count"], 0)

        self.client.post(
            "/admin/seasons/1/playoffs/seeds",
            data={
                "_csrf_token": token,
                "seed_1": "1",
                "seed_2": "2",
            },
        )
        with self.app.app_context():
            playoff_games = get_db().execute(
                "SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'"
            ).fetchall()
        self.assertEqual(len(playoff_games), 1)
        self.assertEqual(playoff_games[0]["status"], "needs_schedule")

    def test_admin_can_publish_schedule_and_enter_public_box_score(self):
        token = self._sign_in()
        response = self.client.post(
            "/admin/seasons",
            data={
                "_csrf_token": token,
                "name": "Winter League",
                "start_date": "2026-01-05",
                "end_date": "2026-01-30",
                "playable_days": ["0"],
                "game_times": "18:00\n19:30",
                "venues": "Community Gym",
                "teams": "Northside\nDowntown",
            },
        )
        self.assertEqual(response.status_code, 302)
        season_page = self.client.get(response.location)
        token = self._csrf(season_page)

        with self.app.app_context():
            connection = get_db()
            teams = connection.execute(
                "SELECT id, name FROM teams ORDER BY name"
            ).fetchall()
        for team, player_name in zip(teams, ("Jordan Lee", "Sam Rivera")):
            self.client.post(
                f"/admin/teams/{team['id']}/players",
                data={
                    "_csrf_token": token,
                    "name": player_name,
                    "jersey_number": "7",
                },
            )
        with self.app.app_context():
            players = [
                row["id"] for row in get_db().execute(
                    "SELECT id FROM players ORDER BY id"
                ).fetchall()
            ]

        response = self.client.post(
            "/admin/seasons/1/complete-setup",
            data={"_csrf_token": token},
        )
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            connection = get_db()
            generated_games = connection.execute(
                "SELECT COUNT(*) AS count FROM games WHERE season_id = 1"
            ).fetchone()["count"]
            games = connection.execute(
                "SELECT * FROM games WHERE season_id = 1 ORDER BY id"
            ).fetchall()
            self.assertEqual(generated_games, 2)

        original_second_date = games[1]["game_date"]
        self.client.post(
            f"/admin/games/{games[1]['id']}/schedule",
            data={
                "_csrf_token": token,
                "game_date": games[0]["game_date"],
                "game_time": games[0]["game_time"],
                "venue": games[0]["venue"],
                "status": "scheduled",
            },
        )
        with self.app.app_context():
            unchanged_date = get_db().execute(
                "SELECT game_date FROM games WHERE id = ?",
                (games[1]["id"],),
            ).fetchone()["game_date"]
        self.assertEqual(unchanged_date, original_second_date)

        self.client.post(
            "/admin/seasons/1/publish",
            data={"_csrf_token": token},
        )
        with self.app.app_context():
            game = get_db().execute(
                "SELECT * FROM games WHERE season_id = 1 ORDER BY id LIMIT 1"
            ).fetchone()
            game_id = game["id"]

        response = self.client.post(
            f"/admin/games/{game_id}/result",
            data={
                "_csrf_token": token,
                f"played_{players[0]}": "on",
                f"points_{players[0]}": "12",
                f"turnovers_{players[0]}": "2",
                f"threes_made_{players[0]}": "2",
                f"threes_attempted_{players[0]}": "4",
                f"played_{players[1]}": "on",
                f"points_{players[1]}": "8",
                f"turnovers_{players[1]}": "1",
                f"threes_made_{players[1]}": "1",
                f"threes_attempted_{players[1]}": "2",
            },
        )
        self.assertEqual(response.status_code, 302)
        public_page = self.client.get("/")
        self.assertEqual(public_page.status_code, 200)
        self.assertIn(b"Northside", public_page.data)
        self.assertIn(b"12", public_page.data)
        box_score = self.client.get(f"/games/{game_id}")
        self.assertEqual(box_score.status_code, 200)
        self.assertIn(b"Jordan Lee", box_score.data)
        self.assertIn(b"TOV", box_score.data)
        self.assertEqual(self.client.get("/schedule").status_code, 200)
        self.assertEqual(self.client.get(f"/teams/{teams[0]['id']}").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/games/{game_id}").status_code, 200)
        self.client.post(
            f"/admin/teams/{teams[0]['id']}/players",
            data={
                "_csrf_token": token,
                "name": "Late Addition",
            },
        )
        with self.app.app_context():
            roster_count = get_db().execute(
                "SELECT COUNT(*) AS count FROM players WHERE season_id = 1"
            ).fetchone()["count"]
        self.assertEqual(roster_count, 2)

        with self.app.app_context():
            games = get_db().execute(
                "SELECT * FROM games WHERE season_id = 1 ORDER BY id"
            ).fetchall()
            remaining_game = next(item for item in games if item["id"] != game_id)
        self.client.post(
            f"/admin/games/{remaining_game['id']}/schedule",
            data={
                "_csrf_token": token,
                "game_date": remaining_game["game_date"],
                "game_time": remaining_game["game_time"],
                "venue": remaining_game["venue"],
                "status": "canceled",
            },
        )
        response = self.client.post(
            "/admin/seasons/1/close",
            data={"_csrf_token": token},
        )
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            playoff_game = get_db().execute(
                "SELECT * FROM games WHERE season_id = 1 AND phase = 'playoff'"
            ).fetchone()
            self.assertIsNotNone(playoff_game)

        self.assertEqual(self.client.get(response.location).status_code, 200)
        self.client.post(
            f"/admin/games/{playoff_game['id']}/schedule",
            data={
                "_csrf_token": token,
                "game_date": "2026-02-02",
                "game_time": "18:00",
                "venue": "Community Gym",
                "status": "scheduled",
            },
        )
        self.client.post(
            f"/admin/games/{playoff_game['id']}/result",
            data={
                "_csrf_token": token,
                f"played_{players[0]}": "on",
                f"points_{players[0]}": "3",
                f"turnovers_{players[0]}": "0",
                f"threes_made_{players[0]}": "1",
                f"threes_attempted_{players[0]}": "1",
                f"played_{players[1]}": "on",
                f"points_{players[1]}": "2",
                f"turnovers_{players[1]}": "0",
                f"threes_made_{players[1]}": "0",
                f"threes_attempted_{players[1]}": "1",
            },
        )
        with self.app.app_context():
            final_status = get_db().execute(
                "SELECT status FROM seasons WHERE id = 1"
            ).fetchone()["status"]
            player_team_id = get_db().execute(
                "SELECT team_id FROM players WHERE id = ?",
                (players[0],),
            ).fetchone()["team_id"]
        self.assertEqual(final_status, "completed")
        self.assertEqual(self.client.get(f"/bracket").status_code, 200)
        season_team = self.client.get(f"/teams/{player_team_id}")
        self.assertIn(b">15<", season_team.data)


if __name__ == "__main__":
    unittest.main()
