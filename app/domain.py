from collections import defaultdict
from datetime import date, timedelta
import re


def round_robin_pairs(team_ids):
    """Return each pairing twice, with a full first leg before the return leg."""
    participants = list(team_ids)
    if len(participants) < 2:
        raise ValueError("Add at least two teams before generating a schedule.")

    if len(participants) % 2:
        participants.append(None)

    first_leg = []
    for _round in range(len(participants) - 1):
        for index in range(len(participants) // 2):
            first = participants[index]
            second = participants[-index - 1]
            if first is not None and second is not None:
                first_leg.append((first, second))
        participants = [participants[0], participants[-1], *participants[1:-1]]

    return first_leg + [(second, first) for first, second in first_leg]


def generate_schedule(team_ids, start_date, end_date, playable_days, game_times, venues):
    """Assign a double round-robin to available dates and times, one game at a time."""
    if not playable_days or not game_times or not venues:
        raise ValueError("Set at least one playable day, game time, and venue.")

    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (TypeError, ValueError) as error:
        raise ValueError("Enter valid season start and end dates.") from error

    if end < start:
        raise ValueError("The season end date must be on or after its start date.")

    normalized_times = sorted(set(game_times))
    for game_time in normalized_times:
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", game_time):
            raise ValueError(f"Invalid game time: {game_time}. Use HH:MM.")

    dates = []
    current = start
    while current <= end:
        if current.weekday() in playable_days:
            dates.append(current)
        current += timedelta(days=1)

    slots = [(day, game_time) for day in dates for game_time in normalized_times]
    pairings = round_robin_pairs(team_ids)
    pending = list(pairings)
    last_played = {team_id: None for team_id in team_ids}
    played_on_date = defaultdict(set)
    games = []
    venue_index = 0

    for game_date, game_time in slots:
        candidates = [
            pairing for pairing in pending
            if pairing[0] not in played_on_date[game_date]
            and pairing[1] not in played_on_date[game_date]
        ]
        if not candidates:
            continue

        def rest_score(pairing):
            rest = [
                (game_date - last_played[team_id]).days if last_played[team_id] else 10**6
                for team_id in pairing
            ]
            return min(rest), sum(rest)

        pairing = max(candidates, key=rest_score)
        pending.remove(pairing)
        first_team, second_team = pairing
        games.append({
            "team1_id": first_team,
            "team2_id": second_team,
            "game_date": game_date.isoformat(),
            "game_time": game_time,
            "venue": venues[venue_index % len(venues)],
        })
        venue_index += 1
        played_on_date[game_date].update(pairing)
        last_played[first_team] = game_date
        last_played[second_team] = game_date

    if pending:
        raise ValueError(
            "There are not enough valid game slots to fit the complete schedule. "
            "Extend the date range or add playable days or times."
        )

    return games


def calculate_standings(teams, games):
    records = {
        team["id"]: {
            "team_id": team["id"],
            "name": team["name"],
            "played": 0,
            "wins": 0,
            "losses": 0,
            "ties": 0,
            "points_for": 0,
            "points_against": 0,
            "point_diff": 0,
            "win_equivalents": 0,
            "head_to_head": 0,
            "position": 0,
            "seed_tie": False,
        }
        for team in teams
    }

    completed_games = [
        game for game in games
        if game["status"] == "completed"
        and game["score1"] is not None
        and game["score2"] is not None
    ]

    for game in completed_games:
        first = records[game["team1_id"]]
        second = records[game["team2_id"]]
        first_score, second_score = game["score1"], game["score2"]
        first["played"] += 1
        second["played"] += 1
        first["points_for"] += first_score
        first["points_against"] += second_score
        second["points_for"] += second_score
        second["points_against"] += first_score

        if first_score > second_score:
            first["wins"] += 1
            second["losses"] += 1
        elif second_score > first_score:
            second["wins"] += 1
            first["losses"] += 1
        else:
            first["ties"] += 1
            second["ties"] += 1

    primary_groups = defaultdict(list)
    for record in records.values():
        record["point_diff"] = record["points_for"] - record["points_against"]
        record["win_equivalents"] = record["wins"] + record["ties"] * 0.5
        primary_groups[record["win_equivalents"]].append(record)

    for group in primary_groups.values():
        group_ids = {record["team_id"] for record in group}
        head_to_head = {team_id: 0 for team_id in group_ids}
        if len(group) > 1:
            for game in completed_games:
                first_id, second_id = game["team1_id"], game["team2_id"]
                if first_id not in group_ids or second_id not in group_ids:
                    continue
                if game["score1"] > game["score2"]:
                    head_to_head[first_id] += 1
                elif game["score2"] > game["score1"]:
                    head_to_head[second_id] += 1
                else:
                    head_to_head[first_id] += 0.5
                    head_to_head[second_id] += 0.5

        for record in group:
            record["head_to_head"] = head_to_head[record["team_id"]]

    ordered = sorted(
        records.values(),
        key=lambda record: (
            -record["win_equivalents"],
            -record["head_to_head"],
            -record["point_diff"],
            -record["points_for"],
            record["name"].casefold(),
        ),
    )

    previous_key = None
    position = 0
    for index, record in enumerate(ordered, start=1):
        ranking_key = (
            record["win_equivalents"],
            record["head_to_head"],
            record["point_diff"],
            record["points_for"],
        )
        if ranking_key != previous_key:
            position = index
        else:
            record["seed_tie"] = True
            ordered[index - 2]["seed_tie"] = True
        record["position"] = position
        previous_key = ranking_key

    return ordered
