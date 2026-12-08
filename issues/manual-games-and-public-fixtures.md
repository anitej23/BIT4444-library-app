---
labels:
  - ready-for-agent
---

# Managing manual games and public fixtures

## What to build

Let an admin create each Regular Season game manually by choosing its date, time, Venue, and two Season Teams. Enforce the one-game-at-a-time league rule and prevent a Season Team from playing twice on one date. Provide a public fixture list for the latest published Season. Games can be edited or deleted before a Box Score exists; postponements, rescheduling, and cancellations retain the game record and expose its status.

## Acceptance criteria

- [ ] An authorized admin can create a Regular Season game for two different Season Teams in the same Season, with a date, time, and Venue.
- [ ] Attempts to schedule a team against itself, schedule a Season Team twice on one date, or schedule two games in the same time slot are rejected with a clear message and no database change.
- [ ] A scheduled game without a Box Score can be edited or deleted.
- [ ] Postponing, rescheduling, or canceling a game with recorded history preserves its game record and displays the resulting status.
- [ ] Public visitors can see games for the latest published Season as they are created, including dates, times, Venues, completed results, postponed games, and canceled games; no automatic schedule generation or separate schedule-publishing step is introduced.
- [ ] End-to-end tests use the MySQL test database to verify valid creation, all three invalid matchup/time cases, edit/delete eligibility, retained changed-game records, and public visibility.

## Blocked by

- [Creating Seasons and season rosters](./season-setup-and-rosters.md)
