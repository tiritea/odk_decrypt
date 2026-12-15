# POC Template

Django + React proof-of-concept template deployed to DigitalOcean App Platform.

## Stack

- **Backend:** Python 3.12, Django 4.2 LTS, Django REST Framework, PostgreSQL (SQLite for local dev)
- **Frontend:** React 18 + TypeScript (strict), Vite, Mantine 7, TanStack Query v5, React Router 6
- **Formatting:** Biome (frontend), default Django style (backend)
- **Deployment:** DigitalOcean App Platform (two-component: `api` service + `frontend` static site)

## Project layout

```
config/              Django project settings (settings.py, urls.py, wsgi.py)
app/                 Single Django app — see app/CLAUDE.md for patterns
frontend/            React SPA — see frontend/CLAUDE.md for patterns
  src/
    api/             API client functions and types
    pages/           Route components
    theme/kobo/      Mantine theme customization (Kobo-branded)
.do/app.yaml         DigitalOcean App Platform spec
docs/                Deployment guides and procedural references
.claude/             Claude Code config (permissions, slash commands)
```

## Running locally

```bash
# Backend (terminal 1)
source .venv/bin/activate
python manage.py runserver        # runs on :8000

# Frontend (terminal 2)
cd frontend && npm run dev        # runs on :5173, proxies /api to :8000
```

## Key conventions

### Backend

- Django is API-only. Do not add catch-all routes or serve the frontend from Django.
- All API endpoints live under `/api/` (configured in `config/urls.py`).
- Use `DefaultRouter` + `ViewSet` + `ModelSerializer` for new resources.
- Keep everything synchronous (no Celery).
- Single `app/` Django app is fine; don't create multiple apps unless complexity demands it.
- Use `models.TextChoices` / `models.IntegerChoices` for enums, not inline strings.

### Frontend

- Functional components and hooks only.
- All server state through TanStack Query hooks (no global state libraries).
- Always use relative API URLs (`/api/...`). Never hardcode `localhost` or use env vars for the API base.
- CSS/SCSS Modules for component-scoped styles, co-located with components.
- Prefer Mantine components over custom implementations.
- Import `@mantine/core/styles.css` before any other styles in `main.tsx`.
- File naming: `ComponentName.tsx`, `useHookName.ts`, `ComponentName.module.scss`.

### Security

- Never use `CORS_ALLOW_ALL_ORIGINS = True` or `ALLOWED_HOSTS = ['*']`.
- Keep secrets out of code and version control; use environment variables.
- CORS config in `settings.py` is for local dev only; same-domain production doesn't need it.

## Deployment

Deploys as two components in one DO App Platform app. Read these for procedures:

- `docs/DEPLOYMENT.md` -- web UI deployment steps
- `docs/DEPLOYMENT-CLI.md` -- CLI deployment with `doctl`
- `docs/digitalocean-database.md` -- creating a database and user on a DO managed PostgreSQL cluster

The app spec is `.do/app.yaml`. Non-secret env vars are in the spec; secrets (`SECRET_KEY`, `DATABASE_URL`) are added via DO web UI after deployment.

**Warning:** `doctl apps update --spec` replaces entire config; re-add secrets via UI after spec updates.

## Slash commands

- `/dev` -- start both backend and frontend dev servers
- `/deploy` -- pre-deployment verification checklist (does not push or deploy)
- `/migrate` -- generate and apply Django migrations

## Adding a new resource (end-to-end checklist)

1. Add model in `app/models.py`, run `makemigrations` and `migrate`
2. Add serializer in `app/serializers.py`
3. Add ViewSet in `app/views.py`
4. Register in `app/urls.py` router
5. Add TypeScript types in `frontend/src/api/`
6. Add TanStack Query hooks in `frontend/src/api/`
7. Add page component in `frontend/src/pages/`
8. Add route in `frontend/src/App.tsx`
