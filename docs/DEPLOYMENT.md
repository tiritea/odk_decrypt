# DigitalOcean Deployment

This app deploys as **two components**:
- **`api`**: Django backend at `/api/*` and `/admin/*`
- **`frontend`**: React SPA at `/*`

## Steps

1. **Create App** — Go to DO App Platform → Create App → Connect your GitHub repo

2. **Verify Components** — DO should auto-detect two components from `.do/app.yaml`:
   - `api` (Python service)
   - `frontend` (Static Site)

3. **Add Secrets** (under "Settings" → "App-Level Environment Variables")

   For the **`api`** component, add:
   
   | Variable       | Value |
   |----------------|-------|
   | `SECRET_KEY`   | Generate: `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
   | `DATABASE_URL` | Your managed database connection string (or add DB in step 4) |

   > Note: `DEBUG` and `ALLOWED_HOSTS` are already set in `.do/app.yaml`

4. **Add Database** (skip if you added `DATABASE_URL` above)
   
   Click "Create Resources" → Add PostgreSQL database. `DATABASE_URL` is set automatically.

5. **Deploy** — Click Deploy.

6. **Create Admin User** (one-time setup)
   
   1. Go to your app → **Console** tab
   2. Select the `api` component
   3. Run: `python manage.py createsuperuser`
   4. Follow the prompts to set username, email, and password

## Local Development

Run backend and frontend separately:

```bash
# Terminal 1: Django API
python manage.py runserver

# Terminal 2: React frontend
cd frontend && npm run dev
```

Frontend dev server proxies `/api/*` to Django (configured in `vite.config.ts`).

## Troubleshooting

| Problem | Check |
|---------|-------|
| API 400 errors | Is `ALLOWED_HOSTS` set? (should be in app.yaml) |
| API 500 errors | Check `doctl apps logs <app-id> --type run` |
| Frontend not loading | Check `doctl apps logs <app-id> --component frontend --type build` |
| Static files 404 | Did `collectstatic` run? Is WhiteNoise in middleware? |
| Database errors | Is PostgreSQL added? Is `DATABASE_URL` set? |
