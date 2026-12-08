**Video demo:** https://drive.google.com/file/d/1fASA1YMqjmhEscRJFybnRTf6aXiaJjtV/view?usp=sharing

# CourtSide League

A Flask app for running a recreational basketball league. Public pages show the current season's standings, schedule, box scores, team rosters, and player totals. League administration is protected by a configured admin login.

## Features

- Season-specific teams and player rosters
- Double round-robin regular-season schedule generation using configured dates, game times, and venues
- Admin review and publication of generated schedules
- Player points, turnovers, three-pointers made, and three-point attempts
- Team scores calculated from participating players' points
- Standings with tie-aware ranking and league tie-breakers
- Single-elimination playoffs generated from final standings
- Public game box scores, team rosters, and season player totals
- SQLite persistence using Python's standard library

## Run locally

Python 3.9 or later is recommended.

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt

export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export LEAGUE_ADMIN_USERNAME="commissioner"
export LEAGUE_ADMIN_PASSWORD="choose-a-strong-password"

export FLASK_APP=run.py
flask run
```

Open <http://127.0.0.1:5000>. The SQLite database is created at `db/league.sqlite3` on first run. Set `DATABASE_PATH` to use another location.

The admin credentials are read from `LEAGUE_ADMIN_USERNAME` and `LEAGUE_ADMIN_PASSWORD`; there is no public registration. Set a stable `SECRET_KEY` for deployments so admin sessions remain valid across restarts. Deployments should serve the app over HTTPS.

When HTTPS is enabled, set `SESSION_COOKIE_SECURE=true` so browsers only send the admin session cookie over secure connections.

## Season workflow

1. Sign in at `/admin`, create a season, and enter its dates, playable weekdays/times, venues, and teams.
2. Add players to each season roster. Complete setup to generate the regular-season calendar, then review and publish it.
3. Manage postponements/cancellations and enter each completed game's participating players and stats.
4. Once every regular-season game is completed or canceled, close the regular season. Resolve any remaining seed tie and schedule playoff rounds as they become known.
5. After the championship, the season archive is read-only. Closed seasons remain available to admins; public pages show the latest season only.

Rosters lock after the first completed regular-season game. Regular-season ties count as half a win for standings, and playoff games require a winner.

The scorekeeping scope is intentionally limited to points, turnovers, and three-point makes/attempts; team scores are the sum of participating players' points. Ties remain valid because overtime is uncommon and requiring an overtime workflow would add disproportionate effort. The schedule places one game at a time league-wide so a single scorekeeper can cover games and the calendar stays straightforward.

## Run tests

```bash
python -m unittest discover -s tests -v
```
