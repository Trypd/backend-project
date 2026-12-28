# backend-project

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

> Note: validated statically with PyYAML and locally via WSGI (`waitress`) on the audit laptop; Docker Desktop was not installed on that machine.

### First run from a fresh clone

1. Copy `.env.example` to `.env` and set real values:
   - `JWT_SECRET` (long random string)
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (used by BOTH `db` and `web`'s `DATABASE_URL`)
   - Leave or remove `DATABASE_URL` in `.env` for Compose: `docker-compose.yml` overrides `DATABASE_URL` in `web.environment` to `postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}` (host `db`, NOT `localhost`).
2. Build and start everything:
   - `docker compose up -d --build`
   - Compose starts `db` (`postgres:16`) first, waits for `healthcheck` (`pg_isready`) to pass via `depends_on.db.condition: service_healthy`, then starts `web`.
   - `web` runs `flask --app wsgi:app db upgrade` against Postgres on `db:5432` and then `exec gunicorn --bind 0.0.0.0:${PORT:-8000} wsgi:app`.
3. Check health and CRUD from the host:
   - `curl http://localhost:8000/health` -> expect `200` `{"status": "ok"}`.
   - Register + login via `/auth/register` and `/auth/login`, then send `Authorization: Bearer <token>` to `/songs`.
4. Useful commands:
   - Logs: `docker compose logs -f web` or `docker compose logs -f db`
   - Status/health: `docker compose ps`
   - Run migrations manually once off: `docker compose run --rm web flask --app wsgi:app db upgrade`
   - Stop containers (keep DB data): `docker compose down`
   - Stop and WIPE database volume: `docker compose down -v` (deletes `postgres_data`, next `up` starts with an empty database)

### Why data survives `docker compose down` / `up -d`

`db` writes Postgres data files to `/var/lib/postgresql/data`, which is backed by the named volume `postgres_data` (declared under top-level `volumes:`). `docker compose down` removes containers and the default network only, not named volumes. On the next `up -d`, the new `db` container mounts the same `postgres_data` volume with its existing files. `docker compose down -v` deletes named volumes too, which wipes all DB rows.

