# Domain Documentation

## Layout

This repository uses a single-context domain documentation layout:

- Domain terminology: `GLOSSARY.md`
- Architectural decisions: `docs/adr/`

## Consumer rules

- Read `GLOSSARY.md` before domain modeling or implementation work that introduces or changes repository terminology.
- Use the established terms consistently in code, tests, documentation, and issue files.
- Consult `docs/adr/` before changing architecture or behavior governed by an existing decision.
- For a new architectural decision, add an ADR under `docs/adr/` rather than embedding the decision only in conversation or implementation code.
- When a change alters established terminology or architecture, update the relevant domain documentation in the same change.
