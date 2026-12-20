# BriefReady

**BriefReady** is a lightweight, single-page web application that turns raw, ambiguous client messages into structured, ambiguity-checked project briefs and prioritised client clarification questions.

No database, no login, and no API key required.

## Features

- **Split-Pane Workflow**:
  - **Left Pane (Original Request)**: Paste any raw client chat or email (or click **Load Example**). Once analyzed, the original wording is locked verbatim with vague terms (e.g., `"modern"`, `"quickly"`, `"ASAP"`, `"simple"`, `"clean"`) highlighted in amber.
  - **Right Pane (Structured Output)**:
    - **Status Breakdown**:
      - **Confirmed (Green)**: Extracted details backed by exact substring quotes from the original text.
      - **Unclear (Amber)**: Vague wording flagged with the exact quote and why it needs clarification.
      - **Missing (Red)**: Checks 6 core brief dimensions (*Scope/Pages*, *Core Features*, *Content Ownership*, *Deadline/Timeline*, *Budget*, *Definition of Done*) and marks any unstated dimension as `"To be confirmed"`.
    - **Editable Draft Brief & Deliverables Checklist**: Editable brief containing only confirmed details and `"To be confirmed"` for unresolved items, plus a checkable deliverables list.
    - **Prioritised Client Questions**: Short, numbered, editable list of questions ready to send to the client.
    - **One-Click Copy**: `"Copy Brief"` and `"Copy Questions"` buttons with `"Copied!"` confirmation.

## Architecture Overview

- **`main.py`**: FastAPI application serving `POST /api/analyze`, `GET /api/health`, and static frontend assets from `static/`.
- **`analyzer.py`**:
  - **Deterministic Engine (Default)**: Regex and keyword extraction engine that runs 100% locally with zero external dependencies or API keys.
  - **Optional Adaption AI Hook**: Checks `ADAPTION_API_KEY` from environment variables and uses `from adaption import Adaption` with `model="deepseek-v4-flash"`, validating quotes against the original text and silently falling back to the deterministic engine if the key is unset or any error occurs.
- **`static/`**: Lightweight vanilla HTML (`index.html`), CSS (`styles.css`), and JavaScript (`app.js`) served directly by FastAPI.

## Local Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. (Optional) Copy `.env.example` to `.env` if you want to configure `ADAPTION_API_KEY`:
   ```bash
   cp .env.example .env
   ```

4. Run the application:
   ```bash
   uvicorn main:app --reload
   ```

5. Open `http://127.0.0.1:8000` in your browser.

## Deployment (Render / Google Cloud Run)

BriefReady serves its static frontend directly from FastAPI, so it deploys as a single service:

- **Start command**:
  ```bash
  uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
  ```

## AI & Tool Disclosures

- **Google Antigravity**: Used during development to scaffold, implement, and verify the application.
- **Adaption AI (Optional)**: BriefReady includes an optional integration hook for Adaption AI (`deepseek-v4-flash`) when `ADAPTION_API_KEY` is provided. By default, all analysis runs locally via the deterministic Python engine.
