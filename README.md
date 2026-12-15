# HEALOPS AI

Bright responsive Flask + SQLite reliability demo.

## Run
`pip install -r requirements.txt`
`python app.py`
Open http://127.0.0.1:5000

## Deploy
Use the included Render blueprint (`render.yaml`) or deploy as a Python web service with start command `gunicorn app:app --workers 1 --threads 8 --timeout 60`.

## Scope
Auto-healing applies only to in-memory simulated services. Public/third-party websites are not repaired. The assistant is a local rule-based demo, not a cloud LLM. Diagnostics are rule-based, not a trained AI model. Language selector changes key button labels; full translated content is a future enhancement. For production, add authentication, durable job queue, persistent database, monitoring probes, secrets management and authorized recovery integrations.
