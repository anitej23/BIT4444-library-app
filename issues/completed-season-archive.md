---
labels:
  - ready-for-agent
---

# Finalizing Seasons and retaining history

## What to build

Finalize a Season after its championship so its games, Box Scores, Standings, rosters, and player totals remain read-only. Retain completed Seasons for admin reference while keeping the public experience focused on the latest published Season and omitting public archive navigation.

## Acceptance criteria

- [ ] When the championship game is completed, the Season transitions to a completed, read-only state.
- [ ] Admin write attempts against a completed Season's games, results, rosters, Standings, and player totals are rejected with a clear message and do not change stored data.
- [ ] Admins can find and view completed historical Seasons and their final records.
- [ ] Public pages show the latest published Season and do not expose a selector or navigation to historical Seasons.
- [ ] A subsequent Season can be set up without changing the prior Season's records; only one Season can be active at a time.
- [ ] Tests against MySQL verify championship finalization, immutable historical data, admin historical access, public latest-Season selection, and isolation when a new Season is created.

## Blocked by

- [Scheduling and scoring playoff rounds](./playoff-games-and-player-totals.md)
