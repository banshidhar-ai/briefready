# BriefReady

**BriefReady** turns raw, ambiguous client messages into structured, ambiguity-checked project briefs and prioritised client clarification questions — with zero database, zero login, and zero setup friction.

**Live Demo:** https://briefready-f7ce.onrender.com

---

## Key Features

- **3 Project-Type Brief Templates**: **Website** (default), **Mobile App**, and **Graphic / UI Design** — dynamically adapting keyword extraction, 6-dimension completeness checks, deliverables checklists, clarification questions, and one-click **Load Example** prompts.
- **Deterministic Engine (Default) + Live AI Mode**: Works 100% locally with no API key required, with an optional **Live AI** toggle powered by Gemini (OpenAI-compatible endpoint) and strict verbatim substring quote verification.
- **Click-to-Highlight Quote Sync**: Every **Confirmed** (green) and **Unclear** (amber) item links directly to its exact `<mark>` span in the locked verbatim original request — clicking any item smoothly scrolls to and pulses the matching quote.
- **Multi-Format Client Export & Print/PDF**: Toggle **WhatsApp** (`*bold*` + bullets) or **Email** (`Subject:`, greeting, structured brief, sign-off) with live preview updates, one-click **Copy Brief** / **Copy Questions**, and clean A4/Letter **Export / Print PDF** (`@media print`).

---

## Local Setup (Under 2 Minutes)

```bash
git clone https://github.com/banshidhar-ai/briefready.git
cd briefready
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

*(Recommended: use a Python virtual environment such as `python -m venv .venv` before `pip install -r requirements.txt`.)*

---

## Environment Variables (Optional)

```env
GEMINI_API_KEY=your_key_here
```

- **Optional**: Deterministic mode works out of the box without any API key.
- **Safe Fallback**: If `GEMINI_API_KEY` (or `LLM_API_KEY` / `GROQ_API_KEY` / `ADAPTION_API_KEY`) is missing, unreachable, or rate-limited, **Live AI** mode automatically falls back to the Deterministic Engine without crashing.

---

## Architecture Overview

- **Backend (`main.py`, `analyzer.py`)**: Python FastAPI serving `POST /api/analyze`, `GET /api/health`, and static frontend files. Live AI calls the OpenAI-compatible Gemini endpoint (`https://generativelanguage.googleapis.com/v1beta/openai/`) with a cached one-time `/models` lookup (preferring low-latency `flash-lite` / `flash` text models), strict `json_object` output, substring quote verification, and automatic deterministic fallback.
- **Frontend (`static/index.html`, `static/styles.css`, `static/app.js`)**: Lightweight vanilla HTML/CSS/JS split-pane UI with sticky verbatim quote highlighting, editable brief/checklist/questions, and print-ready PDF styling.

---

## AI & Tool Disclosures

- **Google Antigravity**: Used during development to architect, implement, and verify the application.
- **Google Gemini (Optional Live AI)**: Optional enhancement layer via `GEMINI_API_KEY`; Deterministic Python Engine is the default.
