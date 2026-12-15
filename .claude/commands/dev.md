# Start Development Servers

Start both the Django backend and Vite frontend dev servers for local development.

## Steps

1. Check for unapplied migrations:
   ```bash
   python manage.py showmigrations --list | grep '\[ \]'
   ```
   If any unapplied migrations exist, run `python manage.py migrate` first.

2. Start the Django development server on port 8000:
   ```bash
   python manage.py runserver
   ```

3. In a separate process, start the Vite dev server on port 5173:
   ```bash
   cd frontend && npm run dev
   ```

4. Confirm both servers are running and the frontend can reach `/api/auth/me/` through the Vite proxy.

## Notes

- The Vite dev server proxies `/api/*` requests to `http://localhost:8000`
- Django must be running first for API calls to work
- Access the app at `http://localhost:5173`
- Django admin is available at `http://localhost:8000/admin/`
