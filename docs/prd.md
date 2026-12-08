---
labels:
  - ready-for-agent
---

# Basketball Rec League Web App

## Problem Statement

The league administrator needs one dependable place to set up seasons, manage season rosters, schedule games, and record player points after games. Players and spectators need a public place to check upcoming games, final box scores, team rosters, player totals, and which teams are leading.

Today, this information is difficult to keep consistent when it is managed informally. The league needs standings calculated from recorded results, clear separation between regular-season standings and playoff results, and locked historical seasons so that final results do not drift over time.

## Solution

Provide a public, read-only league website and a protected admin area. The admin creates one season at a time, adds season-specific teams and players, generates and reviews a double round-robin schedule, then publishes it. After each game, the admin records participating players' points, turnovers, and three-point makes/attempts. Team scores and Standings are calculated from those Box Scores.

At the end of the Regular Season, the admin closes it to lock its results and generate an eight-team, single-elimination Playoff Bracket. The admin schedules playoff games as matchups become known and enters results round by round. After the championship, the Season is read-only. Public visitors see the latest published Season; admins can access retained historical Seasons.

## User Stories

1. As a league administrator, I want to sign in to a protected admin area, so that only authorized people can change league information.
2. As a league administrator, I want public pages to be read-only, so that visitors cannot alter schedules, results, rosters, or Standings.
3. As a league administrator, I want to create a Season with a name, date range, playable days and times, and Venues, so that the schedule generator has the league's availability.
4. As a league administrator, I want to create and remove Season Teams during setup, so that the Season contains the correct participants before its schedule is generated.
5. As a league administrator, I want to rename a Season Team before the Season is locked, so that I can correct team details without recreating the Season.
6. As a league administrator, I want to add, update, and remove Season Players before the roster lock, so that the public roster and Box Scores use accurate player details.
7. As a league administrator, I want to create a double round-robin schedule in which every pair of Season Teams plays twice, so that the schedule is even and predictable.
8. As a league administrator, I want the schedule generator to place one game at a time league-wide, so that a single scorekeeper can cover every game.
9. As a league administrator, I want each Season Team to play at most once per date and have rest distributed as evenly as possible, so that the generated schedule is practical.
10. As a league administrator, I want generated games assigned to configured dates, times, and Venues, so that games fit within the Season's available calendar.
11. As a league administrator, I want schedule generation to report when there are not enough available game slots, so that I can extend the date range or add playable times before publishing.
12. As a league administrator, I want to review and edit the generated schedule before publishing it, so that generated dates and Venues can be corrected before they become public.
13. As a league administrator, I want to explicitly publish the reviewed schedule, so that visitors never mistake an unreviewed calendar for the official schedule.
14. As a player or spectator, I want to see the latest published Season's schedule, including dates, times, Venues, and game status, so that I know when and where games are played.
15. As a player or spectator, I want postponed and canceled games to remain visible with their status, so that schedule changes are clear rather than appearing as missing games.
16. As a league administrator, I want to postpone, reschedule, or cancel a Regular Season game without deleting its record, so that schedule history remains understandable.
17. As a league administrator, I want to record each player who participated in a completed game, including participants with zero points, so that its Box Score reflects who played.
18. As a league administrator, I want to enter player points, turnovers, three-pointers made, and three-point attempts, so that scorekeeping stays focused on the statistics our rec league uses.
19. As a league administrator, I want stat entry to reject negative or non-integer values and more three-pointers made than attempted, so that invalid Box Scores cannot be saved.
20. As a player or spectator, I want a public Box Score showing both Season Teams' scores and the participating players' recorded stats, so that I can review a game's result.
21. As a player or spectator, I want team scores to equal the sum of participating players' points, so that the Box Score and Standings use a consistent score.
22. As a player or spectator, I want to view each Season Team's roster and each Season Player's cumulative stats, so that I can follow team membership and player performance.
23. As a player or spectator, I want Standings to show games played, wins, losses, ties, points for, points against, and point differential, so that team records and ranking differences are easy to understand.
24. As a player or spectator, I want each Regular Season Tie to count as half a win for Standings, so that rare tied results are reflected without requiring an overtime workflow.
25. As a player or spectator, I want Standings ranked by wins plus half of ties, then head-to-head results among tied teams, point differential, and points scored, so that playoff seeds follow consistent league rules.
26. As a league administrator, I want to resolve a complete tie in playoff seeding by assigning the tied Season Teams' order, so that bracket generation does not rely on arbitrary alphabetical or random ordering.
27. As a league administrator, I want to close the Regular Season only after every scheduled game has been completed or canceled, so that the final Standings are based on a resolved schedule.
28. As a league administrator, I want closing the Regular Season to lock its games and Standings, so that the results used for playoff seeding remain final.
29. As a player or spectator, I want the top eight Season Teams (or all teams if there are fewer than eight) to enter an automatically generated single-elimination Playoff Bracket, so that postseason qualification follows the final Standings.
30. As a player or spectator, I want higher seeds to receive byes when needed and an eight-team bracket to pair seeds 1–8, 4–5, 2–7, and 3–6, so that the bracket is predictable and preserves the agreed seed paths.
31. As a league administrator, I want to assign playoff game dates, times, and Venues round by round, so that I can schedule matchups after their participants are known.
32. As a league administrator, I want playoff games to require a winner, so that each completed game advances exactly one Season Team.
33. As a player or spectator, I want playoff results and Box Scores to be public without changing the locked Regular Season Standings, so that the playoff champion is visible while regular-season seeding stays fixed.
34. As a player or spectator, I want Season Player totals to include both Regular Season and playoff stats, so that each player's final Season totals reflect their full Season.
35. As a league administrator, I want a Season to become read-only after its championship, so that completed Season results, Standings, and stats remain final.
36. As a league administrator, I want to retain historical Seasons in the admin area, so that past results remain available for reference without exposing a public archive selector.
37. As a player or spectator, I want public pages to default to the latest published Season and not expose prior Seasons, so that the public experience stays focused on the current competition.
38. As a league administrator, I want each new Season to use separate Season Team and Season Player records, so that returning participants can be set up simply without implying cross-season identity or transfer history.
39. As a league administrator, I want all Season Team rosters to lock after the first completed Regular Season game, so that no player can change teams during the Season or appear for both sides of a matchup.

## Implementation Decisions

- The application has one League and at most one active Season. A Season has its own Teams and Players; the same named person or team in another Season is a separate record.
- Public users do not need accounts. Public pages expose only the latest published Season and are read-only. Admin access uses configured credentials; there is no public registration or player account system.
- Season, Season Team, Season Player, Regular Season, Standings, Tie, Box Score, and Playoff Bracket use the meanings established in the project Glossary.
- The Regular Season uses a double round-robin. The generator assigns every matchup to the configured Season date range, playable weekdays, game times, and Venues. Only one League game may occupy a time slot; no Season Team may play more than once per date. Rest is balanced where possible. Games have no home/away designation.
- Schedule generation is performed during setup and produces an unpublished calendar for admin review. An admin explicitly publishes the schedule. Regular-season schedule changes retain game records and use scheduled, postponed, or canceled status.
- Team scores are derived from participating Season Players' points. Each Box Score records points, turnovers, three-pointers made, and three-point attempts. A participant with zero stats is included; a rostered nonparticipant is omitted. All recorded stats are nonnegative whole numbers, and makes cannot exceed attempts.
- Standings report GP, W, L, T, points for, points against, and point differential. The primary metric is wins plus half of ties, without dividing by games played. Tied teams are ranked by head-to-head results against the tied group, then Regular Season point differential, then Regular Season points scored. A remaining tie affecting the top eight requires admin seed ordering.
- Rosters may be created and edited before the first completed Regular Season game. After that game, every Season Team roster is locked; in-season transfers are not supported.
- Closing the Regular Season requires every scheduled game to be completed or canceled. It locks Regular Season results and Standings, then generates a separate single-elimination Playoff Bracket for the top eight teams, or all teams when fewer than eight qualify. Higher seeds receive byes as needed. Eight-team first-round pairings are 1–8, 4–5, 2–7, and 3–6, with the top two seeds in opposite halves.
- Admins assign playoff dates, times, and Venues as rounds become known. A completed playoff game requires a winner and advances that Season Team. Playoff Box Scores are separate from Regular Season records; player Season totals aggregate both phases. The full Season becomes read-only after its championship.
- Persistence uses SQLite. The application is server-rendered with Flask and Jinja; domain logic handles schedule generation, Standings calculations, and bracket advancement.
- Admin form submissions are protected against cross-site request forgery. The session secret and admin credentials are configuration values; production must use a stable secret and HTTPS.

## Testing Decisions

- Tests should assert externally observable behavior and resulting records, rather than private helper structure or template implementation details.
- Test the application through Flask's test client using temporary SQLite databases for public pages, admin authorization, season setup, schedule publication, score entry, roster-lock behavior, Standings, Regular Season closure, seed resolution, playoff progression, combined player totals, and completed-season immutability.
- Test schedule generation at its domain boundary for double round-robin coverage, configured date/time assignment, one League game per slot, no team playing twice on one date, rest distribution, and clear failure when there are too few slots.
- Test Standings behavior using completed-game examples covering wins, losses, Ties, half-win ranking, head-to-head and scoring tie-breakers, and complete ties requiring admin seed ordering.
- Test playoff behavior for the agreed eight-team pairings, fewer-than-eight byes, round advancement, winner requirements, and transition to a read-only completed Season.
- Existing project prior art is the `unittest` suite: Flask test-client workflows backed by temporary SQLite databases, plus focused domain tests for the scheduler, standings, and playoff service.
- Avoid adding a separate test framework or lower-level seams unless a specific requirement cannot be covered through these application and domain boundaries.

## Out of Scope

- Multiple leagues or multiple concurrently active Seasons.
- Player/spectator accounts, public registration, player messaging, or role management beyond the league admin.
- Cross-season linked identities for Teams or Players.
- Player trades or transfers during a Season.
- Statistics beyond points, turnovers, three-pointers made, and three-point attempts.
- Live scorekeeping, period-by-period scoring, or overtime workflow.
- Automatic playoff date/time/Venue scheduling.
- Automatic public archive browsing for historical Seasons.
- Advanced schedule optimization for travel, venue capacity across concurrent games, preferences, or a home/away format.
- Editing or reopening completed historical Seasons.

## Further Notes

- Ties are intentionally allowed because overtime is rare and requiring an overtime workflow would add effort for an uncommon result. A Tie counts as half a win in Standings.
- Season history is retained for admins, but completed Seasons are immutable so past results cannot change after the fact.
- Season-scoped records and no in-season transfers keep rosters straightforward and prevent one player from appearing for both sides of a matchup.
- The stat line is intentionally small: each additional statistic requires more data entry and validation, with little value for this league's current needs.
- One game at a time league-wide simplifies scheduling and lets one scorekeeper cover every game.
- These trade-offs are recorded in the accepted architecture decision on season-scoped records and separate playoffs, and in the league's decision notes.
