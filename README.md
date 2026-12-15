# HEALOPS AI — Website Reliability Monitor

A Flask + SQLite prototype for monitoring public HTTP/HTTPS endpoints, storing check history, diagnosing common failure classes, and exporting reports.

## Deploy on Render
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --workers 1 --threads 8 --timeout 120`

## Features
- Add and monitor public HTTP/HTTPS URLs (including custom paths and ports)
- HTTP status, response latency, timestamp and basic diagnostics
- Persistent SQLite check history, monitored URL list, summary metrics and CSV export
- Manual re-check and remove website
- Responsive dashboard

## Important limits
Monitoring is not the same as repairing. HEALOPS can monitor any reachable public URL, but cannot repair arbitrary third-party websites. Actual recovery requires explicit authorization and an integration with the site's hosting/platform or deployment controls. This version does not claim to perform external auto-repair. Checks are initiated by adding a URL or pressing Check; continuous scheduled monitoring requires a persistent worker/scheduler deployment.
Private/local IP destinations are blocked to reduce SSRF risk. Redirects are not followed; add the destination URL separately.
For durable production history on Render, attach a persistent disk and set `HEALOPS_DB` to a path on that disk, or migrate to managed PostgreSQL.
