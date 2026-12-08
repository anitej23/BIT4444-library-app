import hmac
import json
import re

from datetime import date
from functools import wraps

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.database import get_db
from app.domain import generate_schedule
from app.league_service import (
    advance_playoff_winner,
    create_playoff_bracket,
    ordered_for_seeding,
    playoff_seed_ties,
    season_standings,
    tie_groups,
)


bp = Blueprint("main", __name__)

WEEKDAYS = [
    ("Monday", 0),
    ("Tuesday", 1),
    ("Wednesday", 2),
    ("Thursday", 3),
    ("Friday", 4),
    ("Saturday", 5),
    ("Sunday", 6),
]


def csrf_token():
    token = session.get("_csrf_token")
    if token is None:
        import secrets

        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


@bp.context_processor
def inject_template_helpers():
    return {"csrf_token": csrf_token}


@bp.before_app_request
def protect_post_requests():
    if request.method != "POST":
        return
    expected = session.get("_csrf_token")
    provided = request.form.get("_csrf_token", "")
    if not expected or not hmac.compare_digest(expected, provided):
        abort(400, description="The form expired. Reload the page and try again.")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_authenticated"):
            return redirect(url_for("main.admin_login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def _db():
    return get_db()


def _season_or_404(season_id):
    season = _db().execute("SELECT * FROM seasons WHERE id = ?", (season_id,)).fetchone()
    if season is None:
        abort(404)
    return season


def _latest_public_season():
    return _db().execute(
        """
        SELECT * FROM seasons
        WHERE schedule_published = 1
        ORDER BY start_date DESC, id DESC
        LIMIT 1
        """
    ).fetchone()


def _lines(value):
    return [line.strip() for line in value.splitlines() if line.strip()]


def _valid_date(value, field_name):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Enter a valid {field_name}.") from error


def _valid_time(value):
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Enter game times in HH:MM format.")


def _calendar_settings(form):
    start = _valid_date(form.get("start_date", ""), "season start date")
    end = _valid_date(form.get("end_date", ""), "season end date")
    if end < start:
        raise ValueError("Season end date must be on or after its start date.")
    playable_days = sorted({int(day) for day in form.getlist("playable_days")})
    if not playable_days or any(day < 0 or day > 6 for day in playable_days):
        raise ValueError("Choose at least one valid playable day.")
    times = sorted(set(_lines(form.get("game_times", ""))))
    venues = list(dict.fromkeys(_lines(form.get("venues", ""))))
    if not times or not venues:
        raise ValueError("Add at least one game time and one venue.")
    for game_time in times:
        _valid_time(game_time)
    return start, end, playable_days, times, venues


def _standings_for_view(season_id):
    standings = season_standings(_db(), season_id)
    overrides = {
        row["team_id"]: row["seed_order"]
        for row in _db().execute(
            "SELECT team_id, seed_order FROM seed_overrides WHERE season_id = ?",
            (season_id,),
        ).fetchall()
    }
    if tie_groups(standings):
        standings = ordered_for_seeding(_db(), season_id, standings)
    for record in standings:
        record["manual_seed"] = overrides.get(record["team_id"])
    return standings


def _game_query(season_id, phase=None):
    sql = """
        SELECT g.*, t1.name AS team1_name, t2.name AS team2_name,
               winner.name AS winner_name
        FROM games g
        LEFT JOIN teams t1 ON t1.id = g.team1_id
        LEFT JOIN teams t2 ON t2.id = g.team2_id
        LEFT JOIN teams winner ON winner.id = g.winner_team_id
        WHERE g.season_id = ?
    """
    params = [season_id]
    if phase:
        sql += " AND g.phase = ?"
        params.append(phase)
    if phase == "playoff":
        sql += " ORDER BY g.round_number, g.match_number, g.id"
    else:
        sql += " ORDER BY g.game_date, g.game_time, g.round_number, g.match_number, g.id"
    return _db().execute(sql, params).fetchall()


def _safe_next(value):
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return url_for("main.admin_dashboard")


@bp.get("/")
def index():
    season = _latest_public_season()
    if season is None:
        return render_template("index.html", season=None, standings=[], games=[], teams=[])

    standings = _standings_for_view(season["id"])
    games = _game_query(season["id"])
    upcoming = [game for game in games if game["status"] in ("scheduled", "postponed")]
    recent = [game for game in reversed(games) if game["status"] == "completed"]
    teams = _db().execute(
        "SELECT id, name FROM teams WHERE season_id = ? ORDER BY name",
        (season["id"],),
    ).fetchall()
    return render_template(
        "index.html",
        season=season,
        standings=standings,
        games=games,
        featured_games=upcoming[:3] + recent[:3],
        completed_count=len(recent),
        teams=teams,
    )


@bp.get("/schedule")
def public_schedule():
    season = _latest_public_season()
    if season is None:
        flash("The current season schedule has not been published yet.", "info")
        return redirect(url_for("main.index"))
    games = _game_query(season["id"])
    return render_template("schedule.html", season=season, games=games)


@bp.get("/bracket")
def public_bracket():
    season = _latest_public_season()
    if season is None or season["status"] not in ("regular_closed", "completed"):
        abort(404)
    games = _game_query(season["id"], "playoff")
    return render_template("bracket.html", season=season, games=games, admin=False)


@bp.get("/games/<int:game_id>")
def public_game(game_id):
    season = _latest_public_season()
    if season is None:
        abort(404)
    game = _db().execute(
        """
        SELECT g.*, t1.name AS team1_name, t2.name AS team2_name
        FROM games g
        LEFT JOIN teams t1 ON t1.id = g.team1_id
        LEFT JOIN teams t2 ON t2.id = g.team2_id
        WHERE g.id = ? AND g.season_id = ?
        """,
        (game_id, season["id"]),
    ).fetchone()
    if game is None or game["status"] != "completed":
        abort(404)
    stats = _db().execute(
        """
        SELECT gs.*, p.name AS player_name, p.jersey_number, p.team_id,
               t.name AS team_name
        FROM game_stats gs
        JOIN players p ON p.id = gs.player_id
        JOIN teams t ON t.id = p.team_id
        WHERE gs.game_id = ?
        ORDER BY t.name, p.name
        """,
        (game_id,),
    ).fetchall()
    return render_template("game.html", season=season, game=game, stats=stats, admin=False)


@bp.get("/teams/<int:team_id>")
def public_team(team_id):
    season = _latest_public_season()
    if season is None:
        abort(404)
    team = _db().execute(
        "SELECT * FROM teams WHERE id = ? AND season_id = ?",
        (team_id, season["id"]),
    ).fetchone()
    if team is None:
        abort(404)
    players = _db().execute(
        """
        SELECT p.id, p.name, p.jersey_number,
               COALESCE(SUM(gs.points), 0) AS points,
               COALESCE(SUM(gs.turnovers), 0) AS turnovers,
               COALESCE(SUM(gs.threes_made), 0) AS threes_made,
               COALESCE(SUM(gs.threes_attempted), 0) AS threes_attempted
        FROM players p
        LEFT JOIN game_stats gs ON gs.player_id = p.id
        LEFT JOIN games g ON g.id = gs.game_id AND g.status = 'completed'
        WHERE p.team_id = ? AND p.season_id = ?
        GROUP BY p.id
        ORDER BY p.name
        """,
        (team_id, season["id"]),
    ).fetchall()
    return render_template("team.html", season=season, team=team, players=players)


@bp.get("/admin/login")
def admin_login():
    if session.get("admin_authenticated"):
        return redirect(url_for("main.admin_dashboard"))
    return render_template("admin_login.html")


@bp.post("/admin/login")
def admin_login_submit():
    username = current_app.config["LEAGUE_ADMIN_USERNAME"]
    password = current_app.config["LEAGUE_ADMIN_PASSWORD"]
    provided_username = request.form.get("username", "")
    provided_password = request.form.get("password", "")
    if not username or not password:
        flash("Configure LEAGUE_ADMIN_USERNAME and LEAGUE_ADMIN_PASSWORD before signing in.", "danger")
        return render_template("admin_login.html"), 503
    if not (
        hmac.compare_digest(username, provided_username)
        and hmac.compare_digest(password, provided_password)
    ):
        flash("The username or password is incorrect.", "danger")
        return render_template("admin_login.html"), 401
    session.clear()
    session["admin_authenticated"] = True
    return redirect(_safe_next(request.args.get("next")))


@bp.post("/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    return redirect(url_for("main.index"))


@bp.get("/admin")
@admin_required
def admin_dashboard():
    seasons = _db().execute(
        """
        SELECT s.*,
               (SELECT COUNT(*) FROM teams t WHERE t.season_id = s.id) AS team_count
        FROM seasons s ORDER BY s.start_date DESC, s.id DESC
        """
    ).fetchall()
    return render_template("admin_dashboard.html", seasons=seasons, weekdays=WEEKDAYS)


@bp.post("/admin/seasons")
@admin_required
def create_season():
    name = request.form.get("name", "").strip()
    team_names = _lines(request.form.get("teams", ""))

    try:
        start, end, playable_days, times, venues = _calendar_settings(request.form)
        if not name:
            raise ValueError("Enter a season name.")
        if len({team_name.casefold() for team_name in team_names}) != len(team_names):
            raise ValueError("Team names must be unique within the season.")
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_dashboard"))

    connection = _db()
    cursor = connection.execute(
        """
        INSERT INTO seasons (
            name, start_date, end_date, playable_days, game_times, venues, status
        ) VALUES (?, ?, ?, ?, ?, ?, 'setup')
        """,
        (
            name,
            start.isoformat(),
            end.isoformat(),
            json.dumps(playable_days),
            json.dumps(times),
            json.dumps(venues),
        ),
    )
    season_id = cursor.lastrowid
    connection.executemany(
        "INSERT INTO teams (season_id, name) VALUES (?, ?)",
        [(season_id, team_name) for team_name in team_names],
    )
    flash("Season setup saved. Add any remaining teams, then complete setup to generate the schedule.", "success")
    return redirect(url_for("main.admin_season", season_id=season_id))


@bp.get("/admin/seasons/<int:season_id>")
@admin_required
def admin_season(season_id):
    season = _season_or_404(season_id)
    teams = _db().execute(
        """
        SELECT t.*,
               (SELECT COUNT(*) FROM players p WHERE p.team_id = t.id) AS player_count
        FROM teams t WHERE t.season_id = ? ORDER BY t.name
        """,
        (season_id,),
    ).fetchall()
    players_by_team = {
        team["id"]: _db().execute(
            "SELECT * FROM players WHERE team_id = ? ORDER BY name",
            (team["id"],),
        ).fetchall()
        for team in teams
    }
    games = _game_query(season_id)
    schedule_config = {
        "playable_days": set(json.loads(season["playable_days"])),
        "game_times": "\n".join(json.loads(season["game_times"])),
        "venues": "\n".join(json.loads(season["venues"])),
    }
    return render_template(
        "admin_season.html",
        season=season,
        teams=teams,
        players_by_team=players_by_team,
        games=games,
        weekdays=WEEKDAYS,
        schedule_config=schedule_config,
    )


@bp.post("/admin/seasons/<int:season_id>/config")
@admin_required
def update_season_config(season_id):
    season = _season_or_404(season_id)
    if season["status"] != "setup":
        flash("Calendar settings can only be changed during season setup.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))
    try:
        start, end, playable_days, times, venues = _calendar_settings(request.form)
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))

    _db().execute(
        """
        UPDATE seasons
        SET start_date = ?, end_date = ?, playable_days = ?, game_times = ?, venues = ?
        WHERE id = ?
        """,
        (
            start.isoformat(),
            end.isoformat(),
            json.dumps(playable_days),
            json.dumps(times),
            json.dumps(venues),
            season_id,
        ),
    )
    flash("Season calendar settings updated.", "success")
    return redirect(url_for("main.admin_season", season_id=season_id))


@bp.post("/admin/seasons/<int:season_id>/teams")
@admin_required
def add_team(season_id):
    season = _season_or_404(season_id)
    name = request.form.get("name", "").strip()
    if season["status"] != "setup":
        flash("Teams can only be added before schedule generation.", "danger")
    elif not name:
        flash("Enter a team name.", "danger")
    else:
        duplicate = _db().execute(
            "SELECT name FROM teams WHERE season_id = ?",
            (season_id,),
        ).fetchall()
        if any(row["name"].casefold() == name.casefold() for row in duplicate):
            flash("That team name is already in this season.", "danger")
        else:
            _db().execute(
                "INSERT INTO teams (season_id, name) VALUES (?, ?)",
                (season_id, name),
            )
            flash("Team added.", "success")
    return redirect(url_for("main.admin_season", season_id=season_id))


@bp.post("/admin/teams/<int:team_id>/update")
@admin_required
def update_team(team_id):
    team = _db().execute(
        """
        SELECT t.*, s.status AS season_status
        FROM teams t JOIN seasons s ON s.id = t.season_id
        WHERE t.id = ?
        """,
        (team_id,),
    ).fetchone()
    if team is None:
        abort(404)
    name = request.form.get("name", "").strip()
    if team["season_status"] in ("regular_closed", "completed"):
        flash("Team details are locked for this season.", "danger")
    elif not name:
        flash("Enter a team name.", "danger")
    else:
        duplicate = _db().execute(
            "SELECT name FROM teams WHERE season_id = ? AND id != ?",
            (team["season_id"], team_id),
        ).fetchall()
        if any(row["name"].casefold() == name.casefold() for row in duplicate):
            flash("That team name is already in this season.", "danger")
        else:
            _db().execute("UPDATE teams SET name = ? WHERE id = ?", (name, team_id))
            flash("Team name updated.", "success")
    return redirect(url_for("main.admin_season", season_id=team["season_id"]))


@bp.post("/admin/teams/<int:team_id>/delete")
@admin_required
def delete_team(team_id):
    team = _db().execute(
        """
        SELECT t.*, s.status AS season_status
        FROM teams t JOIN seasons s ON s.id = t.season_id
        WHERE t.id = ?
        """,
        (team_id,),
    ).fetchone()
    if team is None:
        abort(404)
    if team["season_status"] != "setup":
        flash("Teams can only be removed before schedule generation.", "danger")
    else:
        _db().execute("DELETE FROM teams WHERE id = ?", (team_id,))
        flash("Team removed.", "success")
    return redirect(url_for("main.admin_season", season_id=team["season_id"]))


@bp.post("/admin/teams/<int:team_id>/players")
@admin_required
def add_player(team_id):
    team = _db().execute(
        """
        SELECT t.*, s.status AS season_status, s.roster_locked
        FROM teams t JOIN seasons s ON s.id = t.season_id
        WHERE t.id = ?
        """,
        (team_id,),
    ).fetchone()
    if team is None:
        abort(404)
    name = request.form.get("name", "").strip()
    jersey_number = request.form.get("jersey_number", "").strip()
    if team["roster_locked"] or team["season_status"] in ("regular_closed", "completed"):
        flash("This season's rosters are locked.", "danger")
    elif not name:
        flash("Enter a player name.", "danger")
    else:
        _db().execute(
            "INSERT INTO players (season_id, team_id, name, jersey_number) VALUES (?, ?, ?, ?)",
            (team["season_id"], team_id, name, jersey_number),
        )
        flash("Player added to the season roster.", "success")
    return redirect(url_for("main.admin_season", season_id=team["season_id"]))


@bp.post("/admin/players/<int:player_id>/update")
@admin_required
def update_player(player_id):
    player = _db().execute(
        """
        SELECT p.*, s.status AS season_status, s.roster_locked
        FROM players p JOIN seasons s ON s.id = p.season_id
        WHERE p.id = ?
        """,
        (player_id,),
    ).fetchone()
    if player is None:
        abort(404)
    name = request.form.get("name", "").strip()
    jersey_number = request.form.get("jersey_number", "").strip()
    if player["roster_locked"] or player["season_status"] in ("regular_closed", "completed"):
        flash("This season's roster is locked.", "danger")
    elif not name:
        flash("Enter a player name.", "danger")
    else:
        _db().execute(
            "UPDATE players SET name = ?, jersey_number = ? WHERE id = ?",
            (name, jersey_number, player_id),
        )
        flash("Player details updated.", "success")
    return redirect(url_for("main.admin_season", season_id=player["season_id"]))


@bp.post("/admin/players/<int:player_id>/delete")
@admin_required
def delete_player(player_id):
    player = _db().execute(
        """
        SELECT p.*, s.status AS season_status, s.roster_locked
        FROM players p JOIN seasons s ON s.id = p.season_id
        WHERE p.id = ?
        """,
        (player_id,),
    ).fetchone()
    if player is None:
        abort(404)
    has_stats = _db().execute(
        "SELECT 1 FROM game_stats WHERE player_id = ? LIMIT 1",
        (player_id,),
    ).fetchone()
    if player["roster_locked"] or player["season_status"] in ("regular_closed", "completed") or has_stats:
        flash("A locked or recorded player cannot be removed.", "danger")
    else:
        _db().execute("DELETE FROM players WHERE id = ?", (player_id,))
        flash("Player removed from the season roster.", "success")
    return redirect(url_for("main.admin_season", season_id=player["season_id"]))


@bp.post("/admin/seasons/<int:season_id>/complete-setup")
@admin_required
def complete_season_setup(season_id):
    season = _season_or_404(season_id)
    if season["status"] != "setup":
        flash("This season is no longer in setup.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))

    team_ids = [
        row["id"] for row in _db().execute(
            "SELECT id FROM teams WHERE season_id = ? ORDER BY id",
            (season_id,),
        ).fetchall()
    ]
    try:
        schedule = generate_schedule(
            team_ids,
            season["start_date"],
            season["end_date"],
            set(json.loads(season["playable_days"])),
            json.loads(season["game_times"]),
            json.loads(season["venues"]),
        )
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))

    connection = _db()
    connection.executemany(
        """
        INSERT INTO games (
            season_id, phase, team1_id, team2_id, game_date, game_time, venue, status
        ) VALUES (?, 'regular', ?, ?, ?, ?, ?, 'scheduled')
        """,
        [
            (
                season_id,
                game["team1_id"],
                game["team2_id"],
                game["game_date"],
                game["game_time"],
                game["venue"],
            )
            for game in schedule
        ],
    )
    connection.execute(
        "UPDATE seasons SET status = 'schedule_ready' WHERE id = ?",
        (season_id,),
    )
    flash(f"Generated {len(schedule)} games. Review the calendar before publishing it.", "success")
    return redirect(url_for("main.admin_season", season_id=season_id))


@bp.post("/admin/seasons/<int:season_id>/publish")
@admin_required
def publish_schedule(season_id):
    season = _season_or_404(season_id)
    if season["status"] != "schedule_ready":
        flash("Only a reviewed schedule can be published.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))
    active = _db().execute(
        "SELECT id FROM seasons WHERE status IN ('active', 'regular_closed') AND id != ?",
        (season_id,),
    ).fetchone()
    if active:
        flash("Close the current active season before publishing another season.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))
    _db().execute(
        "UPDATE seasons SET schedule_published = 1, status = 'active' WHERE id = ?",
        (season_id,),
    )
    flash("The schedule is now public.", "success")
    return redirect(url_for("main.admin_season", season_id=season_id))


@bp.post("/admin/games/<int:game_id>/schedule")
@admin_required
def update_game_schedule(game_id):
    game = _db().execute(
        """
        SELECT g.*, s.status AS season_status, s.venues, s.start_date, s.end_date,
               s.playable_days, s.game_times
        FROM games g JOIN seasons s ON s.id = g.season_id
        WHERE g.id = ?
        """,
        (game_id,),
    ).fetchone()
    if game is None:
        abort(404)
    if game["team1_id"] is None or game["team2_id"] is None or game["status"] in ("waiting", "bye"):
        flash("This playoff matchup is not ready to be scheduled.", "danger")
        return redirect(url_for("main.admin_playoffs", season_id=game["season_id"]))
    if game["status"] == "completed" or game["season_status"] == "completed":
        flash("Completed games cannot be rescheduled.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))
    if game["phase"] == "regular" and game["season_status"] not in ("schedule_ready", "active"):
        flash("The regular-season schedule is locked.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))

    game_date = request.form.get("game_date", "")
    game_time = request.form.get("game_time", "")
    venue = request.form.get("venue", "").strip()
    status = request.form.get("status", "")
    valid_statuses = {"scheduled", "postponed", "canceled"}
    try:
        parsed_game_date = _valid_date(game_date, "game date")
        _valid_time(game_time)
        if venue not in json.loads(game["venues"]):
            raise ValueError("Choose a venue configured for this season.")
        if status not in valid_statuses:
            raise ValueError("Choose a valid game status.")
        if game["phase"] == "regular" and status != "postponed":
            if not game["start_date"] <= game_date <= game["end_date"]:
                raise ValueError("Regular-season games must remain within the season date range.")
            if parsed_game_date.weekday() not in set(json.loads(game["playable_days"])):
                raise ValueError("Choose a configured playable day.")
            if game_time not in json.loads(game["game_times"]):
                raise ValueError("Choose a configured game time.")
        if game["phase"] == "playoff" and status == "canceled":
            raise ValueError("Playoff games must be rescheduled rather than canceled.")
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))

    if status != "canceled":
        collision = _db().execute(
            """
            SELECT id FROM games
            WHERE season_id = ? AND id != ? AND status != 'canceled'
              AND game_date = ? AND game_time = ?
            LIMIT 1
            """,
            (game["season_id"], game_id, game_date, game_time),
        ).fetchone()
        if collision:
            flash("Only one league game can take place at a time.", "danger")
            return redirect(url_for("main.admin_game", game_id=game_id))

        same_day_team = _db().execute(
            """
            SELECT id FROM games
            WHERE season_id = ? AND id != ? AND status != 'canceled'
              AND game_date = ?
              AND (team1_id IN (?, ?) OR team2_id IN (?, ?))
            LIMIT 1
            """,
            (
                game["season_id"], game_id, game_date,
                game["team1_id"], game["team2_id"],
                game["team1_id"], game["team2_id"],
            ),
        ).fetchone()
        if same_day_team:
            flash("A team cannot play more than once on the same date.", "danger")
            return redirect(url_for("main.admin_game", game_id=game_id))

    _db().execute(
        """
        UPDATE games
        SET game_date = ?, game_time = ?, venue = ?, status = ?
        WHERE id = ?
        """,
        (game_date, game_time, venue, status, game_id),
    )
    flash("Game schedule updated.", "success")
    return redirect(url_for("main.admin_game", game_id=game_id))


def _read_stat_value(form, player_id, field):
    value = form.get(f"{field}_{player_id}", "0").strip()
    try:
        parsed = int(value)
    except ValueError as error:
        raise ValueError("Player statistics must be whole numbers.") from error
    if parsed < 0:
        raise ValueError("Player statistics cannot be negative.")
    return parsed


@bp.post("/admin/games/<int:game_id>/result")
@admin_required
def save_game_result(game_id):
    connection = _db()
    game = connection.execute(
        """
        SELECT g.*, s.status AS season_status
        FROM games g JOIN seasons s ON s.id = g.season_id
        WHERE g.id = ?
        """,
        (game_id,),
    ).fetchone()
    if game is None:
        abort(404)
    if game["phase"] == "regular" and game["season_status"] != "active":
        flash("Regular-season results can only be entered before the season closes.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))
    if game["phase"] == "playoff" and game["season_status"] != "regular_closed":
        flash("Playoff results can only be entered before the full season is complete.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))
    if game["phase"] == "playoff" and game["status"] == "completed":
        flash("Completed playoff games cannot be edited because later rounds depend on their winner.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))
    allowed_statuses = ("scheduled", "postponed", "completed") if game["phase"] == "regular" else ("scheduled", "postponed")
    if game["status"] not in allowed_statuses:
        flash("This game is not available for score entry.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))

    players = connection.execute(
        """
        SELECT id, team_id, name
        FROM players
        WHERE season_id = ? AND team_id IN (?, ?)
        ORDER BY team_id, name
        """,
        (game["season_id"], game["team1_id"], game["team2_id"]),
    ).fetchall()
    entries = []
    team_counts = {game["team1_id"]: 0, game["team2_id"]: 0}
    try:
        for player in players:
            if request.form.get(f"played_{player['id']}") != "on":
                continue
            entry = {
                "player_id": player["id"],
                "team_id": player["team_id"],
                "points": _read_stat_value(request.form, player["id"], "points"),
                "turnovers": _read_stat_value(request.form, player["id"], "turnovers"),
                "threes_made": _read_stat_value(request.form, player["id"], "threes_made"),
                "threes_attempted": _read_stat_value(request.form, player["id"], "threes_attempted"),
            }
            if entry["threes_made"] > entry["threes_attempted"]:
                raise ValueError("Three-pointers made cannot exceed three-point attempts.")
            entries.append(entry)
            team_counts[player["team_id"]] += 1
        if not entries or not all(team_counts.values()):
            raise ValueError("Record at least one participating player for each team.")
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))

    scores = {
        team_id: sum(entry["points"] for entry in entries if entry["team_id"] == team_id)
        for team_id in team_counts
    }
    if game["phase"] == "playoff" and scores[game["team1_id"]] == scores[game["team2_id"]]:
        flash("A playoff game must have a winner. Enter the final score after overtime.", "danger")
        return redirect(url_for("main.admin_game", game_id=game_id))

    winner_team_id = None
    if scores[game["team1_id"]] > scores[game["team2_id"]]:
        winner_team_id = game["team1_id"]
    elif scores[game["team2_id"]] > scores[game["team1_id"]]:
        winner_team_id = game["team2_id"]

    connection.execute("DELETE FROM game_stats WHERE game_id = ?", (game_id,))
    connection.executemany(
        """
        INSERT INTO game_stats (
            game_id, player_id, points, turnovers, threes_made, threes_attempted
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                game_id,
                entry["player_id"],
                entry["points"],
                entry["turnovers"],
                entry["threes_made"],
                entry["threes_attempted"],
            )
            for entry in entries
        ],
    )
    connection.execute(
        """
        UPDATE games
        SET score1 = ?, score2 = ?, winner_team_id = ?, status = 'completed'
        WHERE id = ?
        """,
        (scores[game["team1_id"]], scores[game["team2_id"]], winner_team_id, game_id),
    )

    if game["phase"] == "regular":
        connection.execute(
            "UPDATE seasons SET roster_locked = 1 WHERE id = ?",
            (game["season_id"],),
        )
    else:
        advance_playoff_winner(connection, game_id, winner_team_id)

    flash("Box score saved.", "success")
    return redirect(url_for("main.admin_game", game_id=game_id))


@bp.get("/admin/games/<int:game_id>")
@admin_required
def admin_game(game_id):
    game = _db().execute(
        """
        SELECT g.*, t1.name AS team1_name, t2.name AS team2_name,
               s.name AS season_name, s.venues, s.status AS season_status
        FROM games g
        LEFT JOIN teams t1 ON t1.id = g.team1_id
        LEFT JOIN teams t2 ON t2.id = g.team2_id
        JOIN seasons s ON s.id = g.season_id
        WHERE g.id = ?
        """,
        (game_id,),
    ).fetchone()
    if game is None:
        abort(404)
    players = _db().execute(
        """
        SELECT p.id, p.name, p.jersey_number, p.team_id, t.name AS team_name,
               gs.points, gs.turnovers, gs.threes_made, gs.threes_attempted
        FROM players p
        JOIN teams t ON t.id = p.team_id
        LEFT JOIN game_stats gs ON gs.player_id = p.id AND gs.game_id = ?
        WHERE p.season_id = ? AND p.team_id IN (?, ?)
        ORDER BY t.name, p.name
        """,
        (game_id, game["season_id"], game["team1_id"], game["team2_id"]),
    ).fetchall()
    return render_template(
        "admin_game.html",
        game=game,
        players=players,
        venues=json.loads(game["venues"]),
    )


@bp.post("/admin/seasons/<int:season_id>/close")
@admin_required
def close_regular_season(season_id):
    season = _season_or_404(season_id)
    if season["status"] != "active":
        flash("Only the active regular season can be closed.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))
    unresolved = _db().execute(
        """
        SELECT COUNT(*) AS count FROM games
        WHERE season_id = ? AND phase = 'regular'
          AND status NOT IN ('completed', 'canceled')
        """,
        (season_id,),
    ).fetchone()["count"]
    if unresolved:
        flash("Complete or cancel every regular-season game before closing the season.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))

    _db().execute(
        "UPDATE seasons SET status = 'regular_closed' WHERE id = ?",
        (season_id,),
    )
    standings = season_standings(_db(), season_id)
    if playoff_seed_ties(standings):
        flash("Regular season locked. Resolve tied playoff seeds to generate the bracket.", "warning")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))
    try:
        count = create_playoff_bracket(_db(), season_id)
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))
    flash(f"Regular season locked and playoff bracket generated for {count} teams.", "success")
    return redirect(url_for("main.admin_playoffs", season_id=season_id))


@bp.get("/admin/seasons/<int:season_id>/playoffs")
@admin_required
def admin_playoffs(season_id):
    season = _season_or_404(season_id)
    if season["status"] not in ("regular_closed", "completed"):
        flash("Close the regular season before managing its playoff bracket.", "danger")
        return redirect(url_for("main.admin_season", season_id=season_id))
    standings = _standings_for_view(season_id)
    games = _game_query(season_id, "playoff")
    return render_template(
        "bracket.html",
        season=season,
        games=games,
        admin=True,
        standings=standings,
        seed_ties=playoff_seed_ties(season_standings(_db(), season_id)),
    )


@bp.post("/admin/seasons/<int:season_id>/playoffs/seeds")
@admin_required
def resolve_playoff_seeds(season_id):
    season = _season_or_404(season_id)
    if season["status"] != "regular_closed":
        flash("Playoff seeds can only be resolved after the regular season closes.", "danger")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))
    if _db().execute(
        "SELECT 1 FROM games WHERE season_id = ? AND phase = 'playoff' LIMIT 1",
        (season_id,),
    ).fetchone():
        flash("The playoff bracket has already been generated.", "danger")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))
    standings = season_standings(_db(), season_id)
    groups = playoff_seed_ties(standings)
    if not groups:
        flash("There are no unresolved seed ties.", "info")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))

    connection = _db()
    try:
        seed_assignments = []
        for group in groups:
            chosen = []
            group_start = group[0]["position"]
            for record in group:
                try:
                    order = int(request.form.get(f"seed_{record['team_id']}", ""))
                except ValueError as error:
                    raise ValueError("Choose a seed order for every tied team.") from error
                if order < 1 or order > len(group):
                    raise ValueError("Seed order must include each position in the tied group once.")
                chosen.append((record["team_id"], group_start + order - 1))
            if len({order for _, order in chosen}) != len(group):
                raise ValueError("Each tied team must have a different seed order.")
            seed_assignments.append((group, chosen))
        for group, chosen in seed_assignments:
            connection.execute(
                "DELETE FROM seed_overrides WHERE season_id = ? AND team_id IN (%s)"
                % ",".join("?" for _ in group),
                [season_id, *[record["team_id"] for record in group]],
            )
            connection.executemany(
                "INSERT INTO seed_overrides (season_id, team_id, seed_order) VALUES (?, ?, ?)",
                [(season_id, team_id, order) for team_id, order in chosen],
            )
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))

    try:
        count = create_playoff_bracket(connection, season_id)
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("main.admin_playoffs", season_id=season_id))
    flash(f"Seed order saved. Playoff bracket generated for {count} teams.", "success")
    return redirect(url_for("main.admin_playoffs", season_id=season_id))


@bp.errorhandler(400)
def bad_request(error):
    return render_template("page-400.html", error=error), 400


@bp.errorhandler(404)
def page_not_found(error):
    return render_template("page-404.html"), 404
