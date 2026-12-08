# Reflection

## Where the agent and its skills helped me

The skills gave me a clear order to work in, and the agent did a lot of work fast. The grill session asked me 14 rounds of questions and gave a recommended answer for each one, which made me think about rules I would have missed on my own, like what happens to standings when there is a tie, or what happens if a player switches teams mid season (grill-transcript.md lines 216 and 296). Writing my reasons down made my decisions clearer (lines 855 to 863). to-prd turned all of that into a full PRD in a few minutes (commit f50a1a4), and to-issues split it into 7 small issues that each go from the database to the UI (commit 78f1f47). The agent also wrote a seed file with realistic demo data that I could load right away (commit 44d0b01).

## Where the agent and its skills misled me

1. **It built the whole app during the grill.** The grill skill only says to interview me. After I confirmed the design, the agent kept going and built 27 files of code before there was any PRD or issues (grill-transcript.md, end of Message 1). That skipped the whole spec driven workflow.
2. **It picked the database on its own.** The agent never asked me about the database and chose SQLite, even though the assignment requires MySQL. I had to fix this in the PRD (commit ac7ed68) and add real MySQL files (commit 44d0b01, defect D1).
3. **Its MySQL code did not actually run.** The schema it wrote failed in MySQL Workbench because of a CHECK rule MySQL does not allow (defect D2, fixed in 0622758). The agent said it could not test the script because no MySQL client was installed, but it still reported the work as done. I only caught it because I ran the file myself.
4. **The skills pushed toward extra scope.** The setup skill recommended GitHub Issues and a .scratch folder instead of the folders the assignment needs, and the grill recommendations kept adding features like season history, playoffs and an automatic schedule generator. I cut the generator in the PRD because it pushed the project past the 6 to 12 issue limit (commit ac7ed68).

## What I would do differently

I would type my own answers in the grill instead of clicking the offered options, so every choice has a reason in the transcript from the start. I would also tell the agent at the start of each skill to stop when the skill is done and not write code. I would set up MySQL before starting so I could test every database file the agent wrote right away. Finally, I would start earlier, so I had time to finish switching the app itself from SQLite to MySQL, which is the biggest defect still left.

## One pro and one con of AI assisted coding

**Pro:** the agent turned my answers into a PRD, issues, schema and seed data in minutes, and the grill questions helped me think through rules I would not have thought of.

**Con:** the agent will confidently go beyond what you asked and report work as finished when it was never tested. I had to check everything it made, and the defects I found were only caught because I ran the code myself.
