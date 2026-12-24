# Shared note-taking app (Plan B scaffold)

This folder is a **scaffold only**. It is Plan B: optimistic concurrency with a per-note version, `If-Match`, conflict detection, and refresh. The working FastAPI app, React app, and pytest suite are not implemented here.

## Start (after implementation)

The documented start command will be, from this folder:

```text
docker compose up
```

That command is intended to bring up `db`, `backend`, and `frontend`. This scaffold does not claim that `docker compose up` already runs the product.

## Tests (after implementation)

Backend tests will run separately from start, after the stack is up:

```text
docker compose exec backend pytest
```

## Planned URLs

- `http://localhost:3000/login` — React login page
- `http://localhost:3000/` — React main notes page
- `http://localhost:3000/admin` — React admin page
- `http://localhost:8000/api/health` — backend health

## Bootstrap admin

The first admin will be created from `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`. Copy `.env.example` to `.env` and set placeholder values before a later implementation is started. Do not put real secrets in source files.
