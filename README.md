# BriefReady

**BriefReady** is a lightweight, stateless, single-page web application (FastAPI + Vanilla HTML/CSS/JS) that turns raw, ambiguous client messages into structured, ambiguity-checked project briefs and prioritised client clarification questions.

No database, no login, and no API key required.

---

## Quick Start (Under 2 Minutes)

```bash
# 1. Clone the repository
git clone https://github.com/banshidhar-ai/briefready.git
cd briefready

# 2. Create & activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

*(Optional)* To enable Live Adaption AI mode (`deepseek-v4-flash`), copy `.env.example` to `.env` and set `ADAPTION_API_KEY`. Without it, BriefReady runs 100% locally on its deterministic engine.

---

## Core & Round 3 Features

1. **Click-to-Highlight Quote Sync**:
   - Every **Confirmed** (green) and **Unclear** (amber) item in the analysis response carries exact character-span offsets (`start`, `end`, `span_id`) tied to the locked verbatim original request.
   - Clicking any Confirmed or Unclear card in the right pane smoothly scrolls the left pane to the exact `<mark data-span-id="...">` element and triggers a high-contrast pulse animation.
2. **Project-Type Brief Templates**:
   - Built-in template selector for **Website** (default), **Mobile App**, and **Graphic / UI Design**.
   - Dynamically adapts regex/keyword extraction patterns, 6-dimension missing notes, default deliverables checklist, clarification questions, and one-click **Load Example** sample requests.
3. **Multi-Format Client Export & Live Adaption AI Mode**:
   - **WhatsApp vs. Email Toggle**: Formats both **Copy Brief** and **Copy Questions** for instant paste (`*bold*` + bullets for WhatsApp; Subject line + greeting + sign-off for Email).
   - **Export / Print PDF**: Clean `@media print` stylesheet exports the locked original request, status breakdown, editable brief, deliverables checklist, and questions onto A4/Letter without UI chrome.
   - **Deterministic vs. Adaption AI Toggle**: Optional `use_ai` mode powered by `ADAPTION_API_KEY` (`deepseek-v4-flash`) with strict verbatim substring quote verification and automatic silent fallback + clear status badge if the key is unset or unavailable.
4. **6-Dimension Completeness Check**:
   - Evaluates *Scope/Pages*, *Core Features*, *Content Ownership*, *Deadline/Timeline*, *Budget*, and *Definition of Done*, marking any unstated dimension `"To be confirmed"` — never inventing assumptions.

---

## API Endpoints

- `GET /api/health`
  - Returns `{"status": "ok", "ai_configured": <bool>}`.
- `POST /api/analyze`
  - Request body:
    ```json
    {
      "request_text": "Build a modern website quickly.",
      "project_type": "website",
      "use_ai": false
    }
    ```
    (`project_type` and `use_ai` are optional; defaults are `"website"` and `false`.)
  - Returns `original_text`, `project_type`, `engine`, `ai_status`, `status_message`, `highlight_spans`, `confirmed`, `unclear`, `missing`, `draft_brief`, `deliverables`, and `questions`.

---

## Testing Scenarios

- **Website Template**: Click **Website** -> **Load Example** (`"Build a modern website quickly."`) -> **Analyze Request**. Verifies `"website"` confirmed, `"modern"` and `"quickly"` flagged unclear, and 5 missing dimensions marked `"To be confirmed"`.
- **Mobile App Template**: Click **Mobile App** -> **Load Example** -> **Analyze Request**. Verifies iOS/Android, login, and push notifications extracted, with mobile-specific questions (TestFlight/App Store, backend APIs).
- **Graphic / UI Design Template**: Click **Graphic / UI Design** -> **Load Example** -> **Analyze Request**. Verifies logo and Figma UI kit extracted, with design-specific questions (file formats, revision rounds, brand guidelines).
- **Click-to-Highlight Sync**: Click any green or amber card in the right pane; the left pane scrolls to and pulses the matching `<mark>` span.
- **Export & Print**: Toggle **WhatsApp** vs **Email**, click **Copy Brief** / **Copy Questions** (`"Copied!"` feedback), and click **Export / Print PDF**.
- **Edge Cases**: Empty/whitespace input returns HTTP 400 with inline alert; emojis/special characters preserve exact span offsets and safe HTML escaping; Live AI toggle without `ADAPTION_API_KEY` falls back cleanly with status badge.

---

## Deployment (Render Free Tier / Cloud Run)

- **Start command**:
  ```bash
  uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
  ```
- **Known Limitations**:
  - **Render Free Tier Cold Start**: Free-tier web services spin down after inactivity; the first request after idle may take 30–50 seconds to wake up.
  - **Stateless by Design**: Briefs are not persisted to a database; refreshing the page resets the workspace.

---

## AI & Tool Disclosures

- **Google Antigravity**: Used during development to architect, implement, and verify the application.
- **Adaption AI (Optional)**: Optional `deepseek-v4-flash` integration when `ADAPTION_API_KEY` is configured; deterministic Python engine is the default.
