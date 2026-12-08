# PRD Changelog

Substantive edits I made to the raw PRD that the agent generated with to-prd. The raw version is in the commit "Raw PRD from to-prd (unchanged)".

| PRD section | What I changed | Reason | Commit |
|---|---|---|---|
| Implementation Decisions | Changed the database from SQLite to MySQL. Added that all tables, keys and constraints live in db/schema.sql, demo data lives in db/seed.sql, and all queries must use parameterized SQL. | The assignment requires a MySQL database with schema.sql and seed.sql files. The agent picked SQLite on its own and never asked me. Parameterized SQL prevents SQL injection from form input. | COMMIT_HASH |
| Testing Decisions | Tests now run against a separate MySQL test database built from db/schema.sql instead of temporary SQLite databases. | If tests run on SQLite they do not prove the real MySQL app works. Foreign keys and unique rules need to be tested on the same database the app uses. | COMMIT_HASH |
| User Stories, Implementation Decisions, Testing Decisions, Out of Scope | Removed the automatic schedule generator, calendar setup and schedule publishing. The admin now creates, edits and deletes each game by hand, and the app rejects a team playing itself, a team playing twice on one date, or two games in the same time slot. | The generator was the most complex feature and pushed the project past the 6 to 12 issue limit. Creating games by hand keeps the same rules with much less to build and test. | COMMIT_HASH |
| User Stories, Testing Decisions | Added a user story and a test rule for invalid input: blank names, duplicate team names in a Season, a team playing itself, and negative or non-number stats must show a clear error message and save nothing. | The assignment requires that invalid input is rejected with a clear message. The raw PRD only covered stat validation and did not say what the user sees. | COMMIT_HASH |
