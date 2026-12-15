# Pre-Deployment Checklist

Verify the application is ready for deployment without actually deploying. All checks run locally.

## Steps

1. Check for unapplied migrations:
   ```bash
   python manage.py showmigrations --list | grep '\[ \]'
   ```
   If any unapplied migrations exist, flag them — they need to be applied before deploying.

2. Run Django system checks:
   ```bash
   python manage.py check --deploy
   ```
   Review any warnings. Not all need to be fixed for a POC, but note any critical issues.

3. Verify the frontend builds without errors:
   ```bash
   cd frontend && npm run build
   ```

4. Run Biome lint checks on frontend code:
   ```bash
   cd frontend && npx biome check src/
   ```

5. Verify Django can collect static files:
   ```bash
   python manage.py collectstatic --noinput --dry-run
   ```

6. Report the results — list any issues found and what needs to be addressed before deployment.

## Notes

- This command does NOT commit, push, or deploy anything
- Deployment is configured in `.do/app.yaml` for DigitalOcean App Platform
- See `docs/DEPLOYMENT.md` and `docs/DEPLOYMENT-CLI.md` for deployment instructions
- Required production env vars: `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DEBUG=False`
