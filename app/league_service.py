from app.domain import calculate_standings


def season_standings(connection, season_id):
    teams = connection.execute(
        "SELECT id, name FROM teams WHERE season_id = ? ORDER BY name",
        (season_id,),
    ).fetchall()
    games = connection.execute(
        """
        SELECT team1_id, team2_id, score1, score2, status
        FROM games
        WHERE season_id = ? AND phase = 'regular'
        """,
        (season_id,),
    ).fetchall()
    return calculate_standings(
        [dict(team) for team in teams],
        [dict(game) for game in games],
    )


def tie_groups(standings):
    groups = []
    current_key = None
    current_group = []
    for record in standings:
        key = (
            record["win_equivalents"],
            record["head_to_head"],
            record["point_diff"],
            record["points_for"],
        )
        if current_group and key != current_key:
            if len(current_group) > 1:
                groups.append(current_group)
            current_group = []
        current_key = key
        current_group.append(record)
    if len(current_group) > 1:
        groups.append(current_group)
    return groups


def playoff_seed_ties(standings, qualifier_limit=8):
    return [
        group for group in tie_groups(standings)
        if group[0]["position"] <= qualifier_limit
    ]


def ordered_for_seeding(connection, season_id, standings):
    overrides = {
        row["team_id"]: row["seed_order"]
        for row in connection.execute(
            "SELECT team_id, seed_order FROM seed_overrides WHERE season_id = ?",
            (season_id,),
        ).fetchall()
    }

    ordered = []
    index = 0
    while index < len(standings):
        record = standings[index]
        key = (
            record["win_equivalents"],
            record["head_to_head"],
            record["point_diff"],
            record["points_for"],
        )
        group = []
        while index < len(standings):
            candidate = standings[index]
            candidate_key = (
                candidate["win_equivalents"],
                candidate["head_to_head"],
                candidate["point_diff"],
                candidate["points_for"],
            )
            if candidate_key != key:
                break
            group.append(candidate)
            index += 1
        if len(group) > 1:
            team_ids = {item["team_id"] for item in group}
            if team_ids.issubset(overrides):
                group.sort(key=lambda item: overrides[item["team_id"]])
        ordered.extend(group)
    return ordered


def _seed_positions(size):
    seeds = [1, 2]
    while len(seeds) < size:
        next_seed = len(seeds) * 2 + 1
        seeds = [value for seed in seeds for value in (seed, next_seed - seed)]
    return seeds


def _round_label(round_number, round_count, qualifier_count):
    if round_number == round_count:
        return "Final"
    if round_number == round_count - 1:
        return "Semifinal"
    if round_number == round_count - 2:
        if qualifier_count == 5 and round_number == 1:
            return "Play-in"
        return "Quarterfinal"
    return f"Round {round_number}"


def create_playoff_bracket(connection, season_id):
    standings = season_standings(connection, season_id)
    overrides = {
        row["team_id"]
        for row in connection.execute(
            "SELECT team_id FROM seed_overrides WHERE season_id = ?",
            (season_id,),
        ).fetchall()
    }
    if any(
        not {record["team_id"] for record in group}.issubset(overrides)
        for group in playoff_seed_ties(standings)
    ):
        raise ValueError("Resolve the remaining playoff seed ties before generating the bracket.")
    if connection.execute(
        "SELECT 1 FROM games WHERE season_id = ? AND phase = 'playoff' LIMIT 1",
        (season_id,),
    ).fetchone():
        raise ValueError("A playoff bracket already exists for this season.")

    seeded = ordered_for_seeding(connection, season_id, standings)
    qualifiers = seeded[:8]
    if len(qualifiers) < 2:
        raise ValueError("At least two teams are needed to create a playoff bracket.")

    bracket_size = 1 << (len(qualifiers) - 1).bit_length()
    round_count = bracket_size.bit_length() - 1
    rounds = []
    for round_number in range(1, round_count + 1):
        game_count = bracket_size // (2 ** round_number)
        current_round = []
        for match_number in range(1, game_count + 1):
            cursor = connection.execute(
                """
                INSERT INTO games (
                    season_id, phase, round_number, match_number, round_label, status
                ) VALUES (?, 'playoff', ?, ?, ?, 'waiting')
                """,
                (
                    season_id,
                    round_number,
                    match_number,
                    _round_label(round_number, round_count, len(qualifiers)),
                ),
            )
            current_round.append(cursor.lastrowid)
        rounds.append(current_round)

    for round_index in range(len(rounds) - 1):
        for game_index, game_id in enumerate(rounds[round_index]):
            next_game_id = rounds[round_index + 1][game_index // 2]
            next_slot = 1 if game_index % 2 == 0 else 2
            connection.execute(
                "UPDATE games SET next_game_id = ?, next_slot = ? WHERE id = ?",
                (next_game_id, next_slot, game_id),
            )

    by_seed = {index + 1: record["team_id"] for index, record in enumerate(qualifiers)}
    for match_index, game_id in enumerate(rounds[0]):
        first_seed, second_seed = _seed_positions(bracket_size)[match_index * 2:match_index * 2 + 2]
        first_team = by_seed.get(first_seed)
        second_team = by_seed.get(second_seed)
        if first_team and second_team:
            connection.execute(
                """
                UPDATE games SET team1_id = ?, team2_id = ?, status = 'needs_schedule'
                WHERE id = ?
                """,
                (first_team, second_team, game_id),
            )
        else:
            advancing_team = first_team or second_team
            connection.execute(
                """
                UPDATE games
                SET team1_id = ?, team2_id = ?, winner_team_id = ?, status = 'bye'
                WHERE id = ?
                """,
                (first_team, second_team, advancing_team, game_id),
            )
            if advancing_team:
                _advance_winner(connection, game_id, advancing_team)

    connection.execute(
        """
        UPDATE games SET status = 'needs_schedule'
        WHERE season_id = ? AND phase = 'playoff'
          AND status = 'waiting' AND team1_id IS NOT NULL AND team2_id IS NOT NULL
        """,
        (season_id,),
    )
    return len(qualifiers)


def _advance_winner(connection, game_id, winner_team_id):
    game = connection.execute(
        "SELECT next_game_id, next_slot FROM games WHERE id = ?",
        (game_id,),
    ).fetchone()
    if game is None:
        raise ValueError("Could not advance the playoff winner.")

    if game["next_game_id"] is None:
        connection.execute(
            "UPDATE seasons SET status = 'completed' WHERE id = (SELECT season_id FROM games WHERE id = ?)",
            (game_id,),
        )
        return

    column = "team1_id" if game["next_slot"] == 1 else "team2_id"
    connection.execute(
        f"UPDATE games SET {column} = ? WHERE id = ?",
        (winner_team_id, game["next_game_id"]),
    )
    next_game = connection.execute(
        "SELECT team1_id, team2_id FROM games WHERE id = ?",
        (game["next_game_id"],),
    ).fetchone()
    if next_game["team1_id"] is not None and next_game["team2_id"] is not None:
        connection.execute(
            "UPDATE games SET status = 'needs_schedule' WHERE id = ? AND status = 'waiting'",
            (game["next_game_id"],),
        )


def advance_playoff_winner(connection, game_id, winner_team_id):
    _advance_winner(connection, game_id, winner_team_id)


