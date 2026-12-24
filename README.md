# Shared note-taking app (Plan B)

This build is Plan B. The backend implements the formal REST API, sessions, authorization, users, groups, memberships, notes with version checks, shares, bootstrap admin, and pytest coverage. The React frontend is still a scaffold.

## Start the database and backend

From this folder, copy the sample environment if needed:

```text
cp .env.example .env
```

Then start Postgres and the backend:

```text
docker compose up db backend
```

The backend waits for Postgres, creates the Plan B schema, bootstraps the first admin when needed, and serves the API on port 8000. Full `docker compose up` remains the eventual start command for `db`, `backend`, and `frontend`; the frontend image is not implemented yet.

## Tests

Tests use a separate Postgres database named `notes_test`. They do not read or write the application database `notes`.

After `db` and `backend` are up:

```text
docker compose exec backend pytest
```

`docker compose up` does not run pytest.

## URLs

- `http://localhost:8000/api/health` — backend health
- `http://localhost:3000/login` — React login page, after the frontend is implemented
- `http://localhost:3000/` — React main notes page, after the frontend is implemented
- `http://localhost:3000/admin` — React admin page, after the frontend is implemented

## Bootstrap admin

On an empty database the backend creates the first admin from `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`. Take the password from `.env`, not from source code.
