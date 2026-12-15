# HEALOPS AI — Full-stack Flask application

Hackathon implementation for PS 13: Self-Healing Web Application Framework.

## Features
- Responsive operations dashboard.
- Flask backend with JSON API endpoints.
- Service health endpoint and controlled failure injection.
- Rule-based probable root-cause diagnosis.
- Safe simulated recovery with post-recovery verification.
- SQLite persistence for incidents, recovery actions, policies and event audit trail.
- Configurable retry, fallback and rollback policy switches.
- Render deployment configuration (`render.yaml`).

## Run locally in VS Code

### 1. Open project
Extract the ZIP and open the `HEALOPS_AI_FullStack` folder in VS Code.

### 2. Create virtual environment (recommended)
Windows PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### 3. Open the app
Visit `http://127.0.0.1:5000`.

### 4. Demo flow
1. Confirm all four services are healthy.
2. Select API timeout, Missing resource, or Database unavailable.
3. Inspect the diagnosis and confidence estimate.
4. Click **Execute safe recovery**.
5. Confirm the service returns to Operational and the incident is saved as Recovered.
6. Refresh the page: incident history and events remain in SQLite.
7. Use Reset demo before repeating.

## API endpoints
- `GET /api/ping` — deployment health check
- `GET /api/health` — service status
- `GET /api/summary` — metrics and policies
- `GET /api/incidents` — incident history
- `GET /api/events` — audit timeline
- `POST /api/simulate` — body: `{"scenario":"api"}`, `"resource"`, or `"database"`
- `POST /api/recover/<incident_id>` — execute safe simulated recovery
- `PUT /api/policies` — body e.g. `{"retry":true}`
- `POST /api/reset` — reset demo state

## Deploy to Render using GitHub
1. Create a GitHub repository, for example `healops-ai`.
2. Upload the contents of this extracted folder to the repository root (the `app.py`, `requirements.txt`, `render.yaml`, `templates/` and `static/` must be at the top level).
3. Push/commit the files.
4. In Render, choose **New + → Blueprint** and connect the GitHub repository.
5. Render reads `render.yaml`. Review and create the service.
6. Wait for deployment to finish, then open the generated `https://...onrender.com` URL.
7. Test `/api/ping`, then use the dashboard failure simulator.

The included Render blueprint configures a persistent disk for SQLite. If you deploy using a different service setup, configure a persistent disk and set `DATABASE_PATH` to a path on that disk; otherwise SQLite data may not persist across instance replacement.

## Important scope / honest technical description
This is a functional hackathon prototype, not a production auto-remediation platform. The failure scenarios are intentionally injected into in-memory demo service states. Recovery changes only those simulated states, then verifies them through the health endpoint. Root-cause explanations are rule-based heuristics, not an ML-trained AI model. The rollback policy is a guardrail/configuration placeholder; no real deployment rollback is performed. Never point this demo at real production infrastructure or claim that it repairs arbitrary external applications.


## Founder Edition UI upgrades
- Language selector: English, Hindi, Kannada, Telugu and Japanese for core dashboard headings and voice responses.
- Browser voice assistant: speech recognition commands for health checks, simulated API/database/resource faults and recovery. Requires a compatible browser (Chrome recommended), microphone permission, and speech service support. Browser speech recognition may rely on browser/vendor online services.
- Text-to-speech responses use the browser SpeechSynthesis API where available.
- Four dashboard themes: Aurora, Light, Midnight and Vibrant; theme preference is stored in browser localStorage.
- Cache-busted JavaScript URL (`app.js?v=2.0`) and delegated scenario click handling.
- Voice commands are convenience controls; all recovery operations still use the same backend API and safe simulated services.

## Supported voice command examples
- "Check health"
- "Simulate API timeout"
- "Database failure"
- "Missing resource"
- "Recover incident"

The voice recognition language follows the selected UI language. Browser support and recognition accuracy vary; keyboard/mouse controls remain available.
