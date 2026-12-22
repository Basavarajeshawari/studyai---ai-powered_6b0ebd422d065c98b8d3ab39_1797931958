# StudyAI — AI-Powered Personalized Learning and Assessment Platform

StudyAI is a full-stack web application that converts study materials (PDF, DOCX, TXT, or pasted text) into structured summaries, interactive flashcards, AI-generated quizzes with explanations, adaptive 7-day study schedules, and learning analytics.

## Tech Stack
- **Frontend:** React (Vite, dark theme), Axios, Chart.js
- **Backend:** Python Flask REST APIs, Pydantic validation, PyPDF2, python-docx
- **AI:** Groq API (`GROQ_MODEL=openai/gpt-oss-120b` by default via `.env`)
- **Storage:** Firebase Firestore with automatic local JSON fallback (`backend/data/`)

## Setup & Running Locally

### 1. Backend (Flask API)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env and add your GROQ_API_KEY
python app.py
```
Backend runs at `http://localhost:5000` (health check: `http://localhost:5000/api/health`).

### 2. Frontend (React Website)
*(Requires Node.js 18+ from https://nodejs.org/)*
```powershell
cd frontend
npm install
npm run dev
```
Website runs at `http://localhost:5173`.

### 3. Run Backend Tests
```powershell
cd backend
pytest
```

### 4. Optional Remote Demo (`ngrok`)
```powershell
ngrok http 5173
```
