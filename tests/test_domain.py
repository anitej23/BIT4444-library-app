import unittest
from collections import Counter

from app.domain import calculate_standings, generate_schedule, round_robin_pairs


class ScheduleTests(unittest.TestCase):
    def test_double_round_robin_meets_each_pair_twice(self):
        team_ids = [1, 2, 3, 4, 5]
        pairings = round_robin_pairs(team_ids)
        counts = Counter(tuple(sorted(pair)) for pair in pairings)

        self.assertEqual(len(pairings), 20)
        self.assertEqual(len(counts), 10)
        self.assertEqual(set(counts.values()), {2})

    def test_generated_schedule_uses_valid_slots_and_never_repeats_a_team_per_day(self):
        schedule = generate_schedule(
            team_ids=[1, 2, 3, 4],
            start_date="2026-01-05",
            end_date="2026-01-30",
            playable_days={0, 2},
            game_times=["18:00", "19:30"],
            venues=["Community Gym", "School Gym"],
        )
        team_dates = set()
        slots = set()

        self.assertEqual(len(schedule), 12)
        for game in schedule:
            slot = (game["game_date"], game["game_time"])
            self.assertNotIn(slot, slots)
            slots.add(slot)
            for team_id in (game["team1_id"], game["team2_id"]):
                team_date = (team_id, game["game_date"])
                self.assertNotIn(team_date, team_dates)
                team_dates.add(team_date)

    def test_schedule_reports_when_available_slots_cannot_fit_all_games(self):
        with self.assertRaisesRegex(ValueError, "not enough valid game slots"):
            generate_schedule(
                team_ids=[1, 2, 3],
                start_date="2026-01-05",
                end_date="2026-01-05",
                playable_days={0},
                game_times=["18:00"],
                venues=["Community Gym"],
            )

    def test_schedule_rejects_noncanonical_times(self):
        with self.assertRaisesRegex(ValueError, "Use HH:MM"):
            generate_schedule(
                team_ids=[1, 2],
                start_date="2026-01-05",
                end_date="2026-01-05",
                playable_days={0},
                game_times=["6:00"],
                venues=["Community Gym"],
            )


class StandingsTests(unittest.TestCase):
    def test_tied_games_count_as_half_a_win_and_can_share_a_position(self):
        teams = [{"id": 1, "name": "North"}, {"id": 2, "name": "South"}]
        games = [
            {
                "team1_id": 1,
                "team2_id": 2,
                "score1": 60,
                "score2": 60,
                "status": "completed",
            },
            {
                "team1_id": 1,
                "team2_id": 2,
                "score1": 55,
                "score2": 55,
                "status": "completed",
            },
        ]

        standings = calculate_standings(teams, games)

        self.assertEqual([row["position"] for row in standings], [1, 1])
        self.assertEqual([row["win_equivalents"] for row in standings], [1.0, 1.0])
        self.assertEqual([row["ties"] for row in standings], [2, 2])
        self.assertTrue(all(row["seed_tie"] for row in standings))


if __name__ == "__main__":
    unittest.main()
