# Defects

Defects I found in the agent's output, how I caught them, and the separate commit that fixed each one.

| Issue | What was wrong | How I caught it | Fix commit |
|---|---|---|---|
| D1: issues/season-setup-and-rosters.md | The PRD requires MySQL with db/schema.sql and db/seed.sql, but the agent built the tables as a SQLite string inside app/database.py and left the db/ folder empty. This fails a PRD requirement. | I read app/database.py and saw `import sqlite3` and the schema written inside Python, then checked db/ and it only had a .gitkeep file. | 44d0b01 |
| D2: issues/season-setup-and-rosters.md | The agent's db/schema.sql put `CHECK (threes_attempted >= threes_made)` on the column itself. MySQL does not allow a column check to reference another column, so the script stopped at the game_stats table and that table was never created. This is a data problem because box score stats had nowhere to be saved. | I ran db/schema.sql in MySQL Workbench and got "Error 3813: Column check constraint game_stats_chk_4 references other column." | 0622758 |
