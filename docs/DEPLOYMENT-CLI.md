# DigitalOcean Deployment (CLI)

Deploy using the DigitalOcean CLI and app spec file. Secrets are managed via the DigitalOcean web UI.

This app deploys as **two components**:
- **`api`**: Django backend at `/api/*` and `/admin/*`
- **`frontend`**: React SPA at `/*`

## Prerequisites

- [Install doctl](https://docs.digitalocean.com/reference/doctl/how-to/install/)
- Authenticate: `doctl auth init`

## Steps

1. **Edit `.do/app.yaml`** — Update the GitHub repo in both components:
   ```yaml
   github:
     repo: YOUR_GITHUB_USERNAME/YOUR_REPO_NAME
   ```

2. **Create the app**
   ```bash
   doctl apps create --spec .do/app.yaml
   ```

3. **Add secrets via DigitalOcean Web UI**
   
   1. Go to [DigitalOcean App Platform](https://cloud.digitalocean.com/apps) and open your app
   2. Go to **Settings** → **App-Level Environment Variables**
   3. Click **Edit** and add (for the `api` component):
      - `SECRET_KEY`: Generate locally with:
        ```bash
        python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
        ```
      - `DATABASE_URL`: Your database connection string (if using a managed database)
   4. For each secret, ensure **Encrypt** is checked
   5. Click **Save** (this triggers a redeploy)

   > Note: `DEBUG` and `ALLOWED_HOSTS` are already set in `.do/app.yaml`

4. **Create Admin User** (one-time setup)
   
   1. Go to [DO App Platform](https://cloud.digitalocean.com/apps) → your app → **Console** tab
   2. Select the `api` component
   3. Run: `python manage.py createsuperuser`
   4. Follow the prompts to set username, email, and password

5. **Done** — Future pushes to `main` trigger automatic redeploys for both components.

## Useful Commands

```bash
doctl apps list                                    # List apps
doctl apps get <app-id>                            # App details
doctl apps logs <app-id>                           # View logs (all components)
doctl apps logs <app-id> --component api           # API logs only
doctl apps logs <app-id> --component frontend      # Frontend logs only
doctl apps list-deployments <app-id>               # Deployment history
doctl apps spec get <app-id>                       # Current app spec
doctl apps create-deployment <app-id>              # Manual deploy
```

## Updating the App Spec

To update the app after changing `.do/app.yaml`:

```bash
doctl apps update <app-id> --spec .do/app.yaml
```

> **Warning:** This replaces the entire app config. Secrets added via web UI will be removed. Re-add `SECRET_KEY` and `DATABASE_URL` via web UI after spec updates.
