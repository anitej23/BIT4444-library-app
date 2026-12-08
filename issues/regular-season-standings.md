---
labels:
  - ready-for-agent
---

# Publishing calculated Standings

## What to build

Calculate and show Regular Season Standings from completed Box Scores. Include the league's agreed record and scoring columns, rank by wins plus half of ties without dividing by games played, and apply the head-to-head and scoring tie-breakers consistently.

## Acceptance criteria

- [ ] Public Standings show GP, W, L, T, points for, points against, and point differential for each Season Team.
- [ ] A win adds one win, a loss adds one loss, and a Tie adds one tie and half a win-equivalent to both Season Teams.
- [ ] Standings rank by win-equivalents (W + 0.5×T), then head-to-head results among teams tied on that metric, then Regular Season point differential, then Regular Season points scored.
- [ ] Teams still equal after all automatic tie-breakers share a Standings position and are identifiable as requiring manual playoff seed resolution.
- [ ] Standings use Regular Season games only and update as eligible Box Scores are recorded.
- [ ] Tests against MySQL verify records and totals across wins, losses, ties, different numbers of games played, head-to-head results, and remaining complete ties.

## Blocked by

- [Recording Box Scores and showing player stats](./box-scores-and-player-stats.md)
