# QuantForge — Installation Guide (Windows / PowerShell)

## Prerequisites
- Python 3.13
- Node.js 24+ and npm 11+
- PostgreSQL running on `localhost:5432`

## 1. Backend Setup
```powershell
cd C:\Users\tejas\Projects\QuantForge\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Create `backend\.env` from the root `.env.example` and configure PostgreSQL credentials and `SECRET_KEY`.

Apply database migrations:
```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Run backend server:
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

## 2. Frontend Setup
```powershell
cd C:\Users\tejas\Projects\QuantForge\frontend
npm install
npm run dev
```
The frontend runs at `http://localhost:5173` and communicates with `http://127.0.0.1:8000` (override via `VITE_API_URL`).
