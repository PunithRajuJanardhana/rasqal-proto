# RASQAL-MVP (fresh)

A minimal FastAPI + Jinja2 MVP that generates MCQs from learning objectives using an LLM (Gemini/OpenAI) with a deterministic local fallback and client-side grading.

Quick start

1. Create and activate a venv (Windows):

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add keys.

3. Seed data:

```powershell
python scripts/seed_modules.py
```

4. Run server:

```powershell
uvicorn app.main:app --reload --env-file .env
```

Open http://127.0.0.1:8000

Notes
- LLM calls are executed with a hard timeout and will fall back to a deterministic generator when unavailable.
- Grading is done in the browser with JavaScript.
