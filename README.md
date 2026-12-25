# Shared note-taking app (Plan B)

This build is Plan B. The backend implements the formal REST API. The React frontend is a test client with login, notes, and admin pages, including Plan B version checks and the conflict panel.

## Start

From this folder, copy the sample environment if needed:

```text
cp .env.example .env
```

Then start the three containers:

```text
docker compose up
```

`docker compose up --build` rebuilds images after a code change. `docker compose down` stops the containers. `docker compose down -v` also removes the Postgres volume.

## Tests

Tests use a separate Postgres database named `notes_test`. They do not read or write the application database `notes`.

After the stack is up:

```text
docker compose exec backend pytest
```

`docker compose up` does not run pytest.

## URLs

- `http://localhost:3000/login` — React login page
- `http://localhost:3000/` — React main notes page
- `http://localhost:3000/admin` — React admin page
- `http://localhost:8000/api/health` — backend health

## Bootstrap admin

On an empty database the backend creates the first admin from `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`. Take the password from `.env`, not from source code.
