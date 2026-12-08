# Grill Decisions

These are the places in the grill session where I chose something different from the agent's recommendation. Line numbers point to grill-transcript.md. When two lines are listed, the first is my answer and the second is where I explained my reason.

| Transcript line | Agent's recommendation | My decision | Reason |
|---|---|---|---|
| 139 | Keep the same teams across seasons and let rosters change | Separate team records per season | This allows for less complexity and keeps each season more simple. |
| 140, 861 | Track 13 stats per player (points, rebounds, assists, steals, blocks, turnovers, fouls, and all shot types) | Track points, turnovers, 3 pointers made and 3 pointers attempted only | Rec leagues mostly track scoring. Every extra stat is another field to build and validate, so the full list would add a lot of scope for little value. |
| 216, 855 | Every game must have a winner | Ties are allowed | Overtime makes ties rare, so blocking them is extra work for something that almost never happens. If one does happen the standings count it as half a win. |
| 217, 857 | Admins can correct past seasons | Lock past seasons | Once a season is over its standings and stats should stay final. If admins can keep editing old games, past results could change after the fact. |
| 296, 859 | Allow player transfers during a season | No transfers within a season | In a rec league each player plays for one team. If players could switch teams mid season, a player could end up on both sides of the same matchup and the stats would be wrong. |
| 662, 863 | Allow games at the same time at different venues | One game at a time league wide | Running one game at a time keeps the schedule generator simpler and lets one scorekeeper cover every game. |
| 708 | Allow roster changes during the season | Freeze rosters after the first game | There should not be trades in a recreational league. |
