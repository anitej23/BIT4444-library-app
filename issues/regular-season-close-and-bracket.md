---
labels:
  - ready-for-agent
---

# Closing the Regular Season and creating the Playoff Bracket

## What to build

Let an admin close a fully resolved Regular Season, locking its games and Standings, then generate a single-elimination Playoff Bracket from the final Standings. Qualify the top eight Season Teams or all teams if fewer than eight qualify. Pause for admin seed ordering when a complete tie affects a qualifying seed.

## Acceptance criteria

- [ ] Regular Season closure is rejected while any game remains scheduled or postponed; completed and canceled games satisfy the closure requirement.
- [ ] Closing locks Regular Season results and Standings against further edits.
- [ ] The bracket includes the top eight Season Teams, or every team when fewer than eight qualify; fewer-than-eight fields receive byes for higher seeds as needed.
- [ ] An eight-team bracket pairs 1–8 and 4–5 in one half, and 2–7 and 3–6 in the other half, keeping seeds 1 and 2 in opposite halves.
- [ ] Standings ties that affect qualifying seeds require the admin to assign a unique order; invalid or incomplete assignments do not create a bracket or partially save seed changes.
- [ ] The generated bracket is publicly viewable and playoff results do not change Regular Season Standings.
- [ ] Tests against MySQL verify closure guards, Regular Season locking, fixed eight-team pairings, smaller-field byes, ties within and outside the qualifying positions, and invalid seed assignment behavior.

## Blocked by

- [Publishing calculated Standings](./regular-season-standings.md)
