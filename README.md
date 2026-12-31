# backend-project

> **Live deployment (Render + Neon Postgres):** `https://backend-project-n3sp.onrender.com`
> - Health: `curl https://backend-project-n3sp.onrender.com/health` -> `200 {"status": "ok"}`
> - Stack: Render free Docker web service (`Dockerfile` + gunicorn on `0.0.0.0:$PORT`) with free Neon PostgreSQL (AWS US West 2 Oregon).
> - Note on free tier: Render sleeps after 15 min idle; first request after sleep can take ~50-60s.

Flask backend API for BE106 with user accounts, JWT auth, and an owned songs resource.

## Setup

- Clone this repository:
  - `git clone https://github.com/Trypd/backend-project.git`
  - `cd backend-project`
- Create and activate a virtual environment (Windows Git Bash):
  - `python -m venv .venv`
  - `source .venv/Scripts/activate`
- Install dependencies:
  - `pip install -r requirements.txt`
- Run the development server:
  - `python run.py`
  - App listens at `http://127.0.0.1:5055`.

## Environment variables

- Copy `.env.example` to `.env`:
  - `cp .env.example .env`
- Set the following variables in `.env`:
  - `DATABASE_URL` (dev falls back to `sqlite:///dev.db` if unset; required in production)
  - `JWT_SECRET` (signing key for JWT tokens; required in production)
- Notes about secrets / not committing `.env`:
  - `.env` holds your real local values and is ignored by `.gitignore`, so it is never committed.
  - `.env.example` only has fake placeholders and is committed so others know which variables to set.

## Database and migrations

- Development database location (sqlite, inside `instance/`):
  - Default URI is `sqlite:///dev.db`, which Flask-SQLAlchemy resolves to `instance/dev.db` inside the project. Override with `DATABASE_URL` in `.env` if needed.
- Initialize migrations:
  - `flask --app run db init` (creates the `migrations/` folder; run once migrations are enabled)
- Apply migrations:
  - `flask --app run db migrate -m "message"` to generate a revision after adding/changing models, then `flask --app run db upgrade` to apply it to the database.
- Current models and migrations: `users` (with `role`) and `songs` tables exist via Alembic migrations (`migrations/`). Run `flask --app app:create_app db upgrade` on a fresh clone.

## Unit 3 CRUD verification

- Full verification walk: [`docs/unit3-crud-transcript.txt`](docs/unit3-crud-transcript.txt) (captured live against local Flask on `127.0.0.1:5055`).
- Auth model: register/login issue HS256 JWTs (`Authorization: Bearer <token>`); `jwt_required` validates the signature and expiry and sets `g.current_user_id` and `g.current_role`. Bad or missing tokens return 401.
- Ownership model: every `Song` row has `user_id` tied to its creator. `GET /songs` filters by `g.current_user_id` with `page`/`per_page` pagination, and by-id GET/PATCH/DELETE check `song.user_id == g.current_user_id` before parsing or mutating. Non-owners get the same 404 body as a missing id; admin-only `/admin/ping` checks `g.current_role == "admin"` and returns 403 otherwise.

## Docker Compose (web + PostgreSQL)

> Verified here by static YAML checks and local WSGI runs (`waitress`); Docker Desktop was not installed on the audit laptop. Commands below are for a machine with Docker Desktop / Docker Engine + Compose v2 installed.

### 1. Clone, configure `.env`, and start

```bash
git clone https://github.com/Trypd/backend-project.git backend-project
cd backend-project
cp .env.example .env
```

Edit `.env` before starting:
- Set `JWT_SECRET` to a long random secret (e.g. `python -c "import secrets; print(secrets.token_hex(32))"`).
- Set `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (local dev defaults are fine).
- Note: Compose overrides `DATABASE_URL` for `web` via `environment:` to `postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}` (host `db`, never `localhost`), so `.env`'s local `sqlite:///dev.db` value for non-Docker dev does not interfere.

Start the stack:

```bash
docker compose up -d --build
docker compose ps
```

- `db` (`postgres:16`) starts first and must pass its `pg_isready` healthcheck (`depends_on.db.condition: service_healthy`) before `web` starts.
- `web` automatically runs `flask --app wsgi:app db upgrade` against Postgres and then starts gunicorn on `0.0.0.0:${PORT:-8000}` (container port `8000`, published to host `8000`).
- To run migrations manually instead or after changes: `docker compose run --rm web flask --app wsgi:app db upgrade`

### 2. Verify endpoints from the host (Git Bash / bash with curl)

Run these in order and check expected status codes:

```bash
# 1) Health check -> expect 200 {"status":"ok"}
curl -i http://localhost:8000/health

# 2) Register a normal user -> expect 201 with id and email
curl -i -X POST http://localhost:8000/auth/register   -H "Content-Type: application/json"   -d '{"email":"alice@example.com","password":"Passw0rd123"}'

# 3) Login and capture JWT -> expect 200 with access_token
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login   -H "Content-Type: application/json"   -d '{"email":"alice@example.com","password":"Passw0rd123"}'   | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 4) Create a song (authenticated) -> expect 201 and user_id matching your user
curl -i -X POST http://localhost:8000/songs   -H "Authorization: Bearer $TOKEN"   -H "Content-Type: application/json"   -d '{"title":"Compose Check","artist":"Postgres Band","bpm":120,"genre":"rock"}'

# 5) List songs (authenticated) -> expect 200 with data.items containing your song and total >= 1
curl -i "http://localhost:8000/songs?page=1&per_page=10"   -H "Authorization: Bearer $TOKEN"
```

(`python3` works in place of `python` on macOS/Linux if that's your binary name.)

### 3. Logs, shutdown, and persistence

- Logs: `docker compose logs -f web` or `docker compose logs -f db`
- Status: `docker compose ps`
- Stop containers, KEEP database data: `docker compose down`
- Restart and confirm persistence: `docker compose up -d`, then re-run login + `GET /songs` above; previously created songs still appear.
- Stop and WIPE database volume: `docker compose down -v` (deletes named volume `postgres_data`; next `up` creates an empty database).
