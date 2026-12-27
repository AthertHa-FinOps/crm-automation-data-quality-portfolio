# Local CRM review console

The dashboard provides a browser interface for the reconciliation exercise in [02-crm-data-quality](../02-crm-data-quality/README.md). It runs the existing Python rules against the original fictional source leads and CRM export on startup.

## Run locally

From the repository root, with Python 3.10 or later:

```sh
python 04-local-demo/app.py
```

Open http://127.0.0.1:8765/ in a browser. Use `--port 8766` if the default port is busy. Stop the server with Ctrl+C.

No extra Python packages, credentials or network connections to external services are required.

## Review a record

- The overview shows record counts, flag occurrences and source-match outcomes.
- Search by CRM ID, name, email or city. Filter by review flag or local review status.
- Select a record to see its original fields, a uniquely matched source row (if available) and suggested formatting. Where an email repeats, the record page links to the other candidate records.
- Enter a proposed review action and the reason for it. The Review history page lists all saved decisions, including prior decisions for the same record.

The review notes are stored in a separate SQLite database at `~/.crm-portfolio-demo/review.sqlite3`. Neither input CSV is edited. A single matching email does not establish identity; conflicting records must be verified before any real CRM correction.

The HTTP server binds to the loopback interface only. It rejects foreign Host headers, uses a per-session form token for writes and escapes record values and notes in the interface.

## Run tests

```sh
python -m unittest discover -s 04-local-demo/tests -v
```

The tests start a temporary local server and database. They verify record counts, search, filtering, source comparison, review history, input rejection, HTML escaping and unchanged source-file hashes.

The GitHub workflow also runs a browser smoke test using Chrome and ChromeDriver on its standard runner. It checks the desktop and narrow-screen layouts, filtering, source comparison, duplicate links and saving a local decision. To repeat it on a machine that already has Chrome and ChromeDriver, run `python scripts/check_dashboard_browser.py`.

This is a single-user portfolio demonstration using fictional records. It does not connect to HubSpot or run an n8n workflow. It does not provide production authentication, multi-user permissions or a tamper-proof audit log.
