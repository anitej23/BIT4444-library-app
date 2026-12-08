---
labels:
  - ready-for-agent
---

# Scheduling and scoring playoff rounds

## What to build

Let the admin schedule each playoff matchup once its participants are known, then record its participating Season Players and final stats. Every completed playoff game must have a winner, and the winner advances through the public Playoff Bracket. Add playoff statistics to player Season totals without changing Regular Season Standings.

## Acceptance criteria

- [ ] An admin can assign a playoff game's date, time, and Venue after the matchup is known; later-round games cannot be scheduled before both participants are determined.
- [ ] The admin can enter playoff Box Scores using the same selected stats and validation rules as Regular Season Box Scores.
- [ ] A tied playoff score is rejected with a clear message and saves no result; every completed playoff game has exactly one advancing winner.
- [ ] Winners advance to the correct next-round matchup, and the championship result identifies the Season champion.
- [ ] Playoff results and Box Scores are public in the bracket and game detail view.
- [ ] Playoff results do not alter the locked Regular Season Standings; public player Season totals combine Regular Season and playoff stats.
- [ ] MySQL-backed end-to-end tests verify scheduling readiness, tied-score rejection and no-write behavior, winner advancement, public bracket/results, combined player totals, and championship completion.

## Blocked by

- [Closing the Regular Season and creating the Playoff Bracket](./regular-season-close-and-bracket.md)
