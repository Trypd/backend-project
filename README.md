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
- Current status if no models/migrations exist yet:
  - No models or migrations exist yet; `migrations/` is not created yet. Once user/song models are added, run `db migrate` and `db upgrade` to create and update the schema.

## Unit 3 CRUD verification

- Full verification walk: [`docs/unit3-crud-transcript.txt`](docs/unit3-crud-transcript.txt) (captured live against local Flask on `127.0.0.1:5055`).
- Auth model: register/login issue HS256 JWTs (`Authorization: Bearer <token>`); `jwt_required` validates the signature and expiry and sets `g.current_user_id` and `g.current_role`. Bad or missing tokens return 401.
- Ownership model: every `Song` row has `user_id` tied to its creator. `GET /songs` filters by `g.current_user_id` with `page`/`per_page` pagination, and by-id GET/PATCH/DELETE check `song.user_id == g.current_user_id` before parsing or mutating. Non-owners get the same 404 body as a missing id; admin-only `/admin/ping` checks `g.current_role == "admin"` and returns 403 otherwise.
