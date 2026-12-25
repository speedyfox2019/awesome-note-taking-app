# Shared note-taking app

## TLDR

From this folder:

```text
cp .env.example .env
docker compose up
```

Then open `http://localhost:3000/login`. Sign in as the bootstrap admin. The username is in `.env` as `BOOTSTRAP_ADMIN_USERNAME`. Take the password from `.env`, not from source code.

Useful URLs:

- `http://localhost:3000/login` — login
- `http://localhost:3000/` — notes
- `http://localhost:3000/admin` — admin
- `http://localhost:8000/api/health` — backend health

Backend tests, after the stack is up:

```text
docker compose exec backend pytest
```

`docker compose up` starts the app. It does not run pytest. `docker compose up --build` rebuilds images after a code change. `docker compose down` stops the containers. `docker compose down -v` also deletes the Postgres volume.

## Testing with the UI

Start the app with `docker compose up`, then open `http://localhost:3000/login`. Log in as the bootstrap admin. The username is in `.env` as `BOOTSTRAP_ADMIN_USERNAME`. Take the password from `.env`, not from source code.

Open `http://localhost:3000/admin`. Create a few users, create some groups, and assign those users to the groups. The admin page lists the users, groups, and memberships so you can confirm each step.

The UI is not the prettiest, but it does the job. It is a way to click through login, admin setup, notes, and sharing in addition to the pytest suite.

## Folder structure

The product is the backend. The frontend is extra.

```text
.
  docker-compose.yml    # db, backend, frontend
  .env.example          # sample environment
  README.md
  backend/              # FastAPI REST API, Postgres access, pytest
  frontend/             # React test client
```

### Backend

`backend/` is the application.

- `backend/app/main.py` creates the FastAPI app, CORS, startup schema setup, and admin bootstrap, then mounts the routers.
- `backend/app/settings.py` reads configuration from environment variables only.
- `backend/app/db.py` opens the Postgres engine and sessions from `DATABASE_URL`.
- `backend/app/models.py` is the SQLAlchemy schema: users, groups, memberships, notes with `version`, shares, and sessions.
- `backend/app/migrations.py` creates that schema on startup.
- `backend/app/access.py` creates and reads those records.
- `backend/app/passwords.py` hashes and checks passwords.
- `backend/app/auth.py` issues session tokens and resolves the current user from `Authorization: Bearer`.
- `backend/app/authorization.py` applies the note read, edit, and share rules.
- `backend/app/bootstrap.py` creates the first admin when the database has none.
- `backend/app/notes_service.py` loads notes and applies the Plan B conditional save.
- `backend/app/routers/` holds the REST resources: health, sessions, users, groups, memberships, notes, and shares. Login is `POST /api/sessions`. There are no `/login` or `/logout` API routes.
- `backend/tests/` is the pytest suite. It uses a separate database, `notes_test`, and covers sessions, authorization, notes, shares, groups, memberships, and Plan B version checks.
- `backend/Dockerfile` builds the API image. The container runs the FastAPI server. Pytest is installed so `docker compose exec backend pytest` works.

The backend is the only process that talks to Postgres.

### Frontend

`frontend/` is a React app used to click through the API: login, notes, sharing, Plan B conflict handling, and admin. It is a bonus test client. It does not replace the pytest suite. The browser calls `http://localhost:8000`. The frontend container only serves the static pages on port 3000.

## Three levels of edit complexity

Sharing a note is the easy part. The harder question is what happens when two people edit the same note.

### A. Naive sharing, last write wins

Users can create notes and share them. A save simply replaces the stored title and body. If two people open the same note and both save, the later save overwrites the earlier one. Both saves look successful. The first person's text is gone, and the app does not warn anyone.

This is the smallest design. It is fine when a note usually has one writer. It is a poor fit when shared notes are edited by more than one person.

### B. Version checks on save

Each note has a version number. Opening a note loads that version. Saving sends the version the editor started from. If the stored version still matches, the save succeeds and the version goes up by one. If someone else saved first, the server rejects the stale save and returns the current note. The second writer sees both texts and chooses whether to keep editing, load the server copy, or explicitly overwrite.

One save is no longer blindly overwritten. The other person still does not see live keystrokes. A conflict shows up when they save, or when they refresh.

### C. Simultaneous edits, like Google Docs

Several people type in the same note at the same time and see each other's changes as they happen. That needs a live channel, usually a WebSocket, plus a merge design such as a CRDT or operational transformation, a live editor, and presence. The current save-and-refresh flow is not enough for that.

## What this build chose

This project implements **B**. A note save requires the version the client loaded. A collision is detected, and at least one writer's text is not silently replaced.

C was left out because of time. The current REST API, sessions, sharing, and version field are a base that can later grow a WebSocket path for simultaneous edits. That would be a new design, not a small change to the current save.
