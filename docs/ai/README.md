# docs/ai: context for AI assistants

Deutsch: [README.de.md](README.de.md)

These files are written for AI assistants that work on the code. They are long and detailed on purpose, because the code
itself carries no comments. People find the overview in the [design notes](../ENTWICKLUNG.md) and the
[developer guide](../DEVELOPER.md).

| File | Content |
| --- | --- |
| [modules.md](modules.md) | what the files do and why they are built this way, sorted by backend, engine, web app and tools. About half of the files have no section |
| [datamodel.md](datamodel.md) | every table of the database, how the tables relate and what happens when something is deleted |

## How to use them

- **With an assistant that can read the project folder** (Claude Code, Copilot, Cursor and others): there is nothing to
  do. The assistant reads [AGENTS.md](../../AGENTS.md) and finds these files from there.
- **With a chat in the browser:** give the AI [AGENTS.md](../../AGENTS.md), the file you want to change and its section
  from `modules.md`. If the change touches the database, add `datamodel.md`.
- **Without an AI:** search `modules.md` for the path of a file, e.g. `services/system/backups.py`. Its section says what the
  file does and why.

If you want an AI to write an add-on, you do not need these files. The program has its own template for that, see
[Creating add-ons with AI](../anleitungen/addons-mit-ki.en.md).

## Keeping them up to date

Whoever changes a file of the program also changes its section here. A new file gets a new section when its name
and code do not say everything. The files describe the
present state only, the history is in git.
