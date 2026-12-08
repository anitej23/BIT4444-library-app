---
labels:
  - ready-for-agent
---

# Recording Box Scores and showing player stats

## What to build

Let an admin enter each participating Season Player's points, turnovers, three-pointers made, and three-point attempts for a game. Derive each Season Team's score from its players' points. Publish the Box Score, Season Team roster, and player cumulative totals. Lock all Season Team rosters after the first completed Regular Season game.

## Acceptance criteria

- [ ] An admin can mark each participating player, including a player with zero stats; rostered players who did not participate are omitted from the Box Score.
- [ ] Each participant has nonnegative whole-number values for points, turnovers, three-pointers made, and three-point attempts; makes cannot exceed attempts.
- [ ] Invalid or missing numeric input produces a clear error and saves no Box Score changes.
- [ ] Each Season Team's final score equals the sum of participating Season Players' points; Regular Season Ties are allowed.
- [ ] A saved Box Score is publicly viewable with both Season Teams' scores and participant names and stats.
- [ ] Public Season Team rosters show their players and cumulative Regular Season totals for the selected stats.
- [ ] After the first completed Regular Season game, all Season Team rosters are locked; additions, edits, removals, and transfers are rejected.
- [ ] End-to-end tests use the MySQL test database to verify score derivation, stat validation and no-write failures, public Box Score/roster output, zero-stat participation, and roster locking.

## Blocked by

- [Managing manual games and public fixtures](./manual-games-and-public-fixtures.md)
