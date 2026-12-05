# QuantForge — Testing Guide

## Backend Unit & API Tests (PowerShell)
```powershell
cd C:\Users\tejas\Projects\QuantForge
.\backend\.venv\Scripts\python.exe -m pytest backend\app\tests -q
```
External providers (OpenAlgo, Upstox, NSE) are mocked in automated tests so tests run deterministically without live broker credentials.

## Frontend Unit & Build Checks (PowerShell)
```powershell
cd C:\Users\tejas\Projects\QuantForge\frontend
npm test
npm run build
```

## Database Migration Check
```powershell
cd C:\Users\tejas\Projects\QuantForge\backend
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe upgrade head
```
