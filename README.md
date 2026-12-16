# Truck Route Planner

A Django and React application for comparing truck routes using weather forecasts and route risk analysis.

## Requirements

- Python 3.9 or newer
- Node.js and npm
- HERE API key
- Mapbox access token (optional; required to display the route map)

## Clone the repository

```bash
git clone <repository-url>
cd weather-truck-routing
```

## Configure and start the backend

From the repository root, create a Python virtual environment and install the backend dependencies:

```bash
python3 -m venv backend/venv
source backend/venv/bin/activate
pip install -r backend/requirements.txt
```

Create `backend/.env` with your local settings:

```dotenv
DJANGO_SECRET_KEY=replace-with-your-secret-key
DEBUG=True
HERE_API_KEY=your-here-api-key

MAPBOX_ACCESS_TOKEN=your-mapbox-access-token

ALLOWED_HOSTS=localhost,127.0.0.1
```

Start the backend:

```bash
cd backend
source venv/bin/activate
python manage.py runserver
```

## Configure and start the frontend

In a second terminal, from the repository root, create `frontend/.env`:

```dotenv
VITE_MAPBOX_ACCESS_TOKEN=your-mapbox-access-token
```

Install dependencies and start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (by default, `http://localhost:5173`).

## Run checks

Run the backend tests:

```bash
cd backend
./venv/bin/python -m pytest
```

Run the frontend lint and production build:

```bash
cd frontend
npm run lint
npm run build
```

## Project layout

- `backend/` — Django API, routing, weather, and risk services
- `frontend/` — React and TypeScript application
- `docs/` — project documentation
