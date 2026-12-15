# Django POC

A Django + React proof of concept application.

## Local Development

### Prerequisites

- Python 3.12+
- Node.js 18+

### Backend Setup

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create admin user (optional)
python manage.py createsuperuser

# Start the API server
python manage.py runserver
```

The API runs at http://localhost:8000. Admin panel at http://localhost:8000/admin/.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The frontend runs at http://localhost:5173. API calls are proxied to Django automatically.

### Running Both

Open two terminals:

```bash
# Terminal 1: Backend
source .venv/bin/activate
python manage.py runserver

# Terminal 2: Frontend
cd frontend
npm run dev
```

Visit http://localhost:5173 to use the app.

