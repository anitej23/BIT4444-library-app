---
labels:
  - ready-for-agent
---

# Creating Seasons and season rosters

## What to build

Give the league administrator a protected sign-in and an end-to-end Season setup flow backed by MySQL. Admins can create a Season with a name and date range, create/rename/remove its Season Teams, and add/update/remove Season Players before the roster lock. Returning teams and players are separate records in each Season. Provide the initial schema and demo seed data needed to run and test the flow.

## Acceptance criteria

- [ ] Admin pages and write actions require the configured administrator credentials; public users do not need accounts and cannot modify data.
- [ ] A Season can be created with a name and valid date range, and Season Teams and Season Players are associated only with that Season.
- [ ] Season Teams can be created, renamed, and removed during setup; duplicate team names in one Season are rejected with a clear message and no database change.
- [ ] Season Players can be added, updated, and removed before the roster lock; blank names are rejected with a clear message and no database change.
- [ ] The database schema defines the needed MySQL tables, keys, foreign keys, and uniqueness constraints; demo seed data provides a representative full Season.
- [ ] All database writes and reads use parameterized SQL; submitted form values are not concatenated into SQL statements.
- [ ] End-to-end tests use a separate MySQL test database initialized from the schema and verify authorization, setup, persistence, invalid-input messages, and unchanged data after rejected input.

## Blocked by

None - can start immediately.
