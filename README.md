# iot-kursach

## Local development

Start the backend after installing `requirements.txt` from `backend/`:

```powershell
cd backend
$env:CAR_RENTAL_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal, start the Create React App frontend:

```powershell
cd frontend
npm install
npm start
```

The backend hashes passwords with scrypt and issues 60-minute bearer tokens.
Existing plaintext passwords in the local SQLite database are migrated to hashes
the next time the backend starts. Configure `CAR_RENTAL_SECRET_KEY` in the
environment before starting the backend so tokens remain valid after restarts.
Production mode (`APP_ENV=production`) refuses to start without this secret.
When initializing an empty production database, also set
`CAR_RENTAL_ADMIN_PASSWORD` to a unique password of at least 12 characters.
Production seeding creates only that administrator; the sample clients and
cars are loaded in development mode only.

The seeded development accounts are `admin@rent.local` / `admin123` and
`ivan@example.com` or `maria@example.com` / `client123`.

## Backend tests

Install the development dependencies and run the API tests from `backend/`:

```powershell
cd backend
..\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
..\venv\Scripts\python.exe -m pytest -q
```

Tests use a temporary in-memory SQLite database and do not modify the local
development database.

Run the Create React App UI tests from `frontend/`:

```powershell
cd frontend
npm test -- --watchAll=false
```