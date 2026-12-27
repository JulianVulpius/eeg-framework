# backend: stores the data

Deutsch: [README.de.md](README.de.md)

A small server that runs on the lab computer (Django with SQLite, or with PostgreSQL when several computers share their
data). It stores studies, subjects and answers, checks the rights of every account, makes reports and exports, and writes
backups. To use the program you do nothing here, the installer brings everything.

**For developers:** `eeg_api/` holds models, interfaces and services, `core/` the settings, `serve.py` the web server of an
installed copy and of the lab network. How to set it up: [developer guide](../docs/DEVELOPER.md). Why it is built this way:
[design notes](../docs/ENTWICKLUNG.md). What the files do: [modules.md](../docs/modules.md).
