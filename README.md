# Shared note-taking app (Plan B)

This build is Plan B. The current implementation covers the SQLAlchemy models, database access, startup schema creation, and pytest coverage for those pieces. REST routes, auth flows, sharing rules, and the React app are not implemented yet.

## Start the database and backend

From this folder, copy the sample environment if needed:

```text
cp .env.example .env
```

Then start Postgres and the backend:

```text
docker compose up db backend
```

The backend waits for Postgres, creates the Plan B schema on the application database, and stays running. It does not serve the REST API yet. Full `docker compose up` is the eventual start command for `db`, `backend`, and `frontend`; the frontend image is still a scaffold.

## Tests

Tests use a separate Postgres database named `notes_test`. They do not read or write the application database `notes`.

After `db` and `backend` are up:

```text
docker compose exec backend pytest
```

`docker compose up` does not run pytest.

## Planned URLs

- `http://localhost:3000/login` — React login page
- `http://localhost:3000/` — React main notes page
- `http://localhost:3000/admin` — React admin page
- `http://localhost:8000/api/health` — backend health

## Bootstrap admin

The first admin will later be created from `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`. Take the password from `.env`, not from source code.
