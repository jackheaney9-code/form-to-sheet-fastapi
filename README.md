# Form-to-Sheet demo

A small FastAPI service that takes a form submission and appends a row to a Google Sheet (via `gspread` and a service account). Credentials come from environment variables. **This repo does not include real credentials.**

If Google is not configured, or if a Sheets write fails, the service appends the same row to a local CSV file so you can run the demo offline.

This is a **portfolio sample**, not a live client intake form. Example names and emails in the docs are fictional.

## Tech stack

- Python 3
- FastAPI and Uvicorn
- gspread and google-auth (optional Google Sheets path)
- pytest and httpx for tests
- Docker (optional)

## Run locally (CSV fallback)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Leave the GOOGLE_* values empty for fallback mode.
uvicorn app.main:app --reload --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for a simple HTML form, or:

```bash
curl -s -X POST http://127.0.0.1:8000/submit \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada Lovelace","email":"ada@example.com","phone":"905-555-0148","message":"Please call back."}'
```

Rows are written to `data/submissions.csv` by default (`CSV_FALLBACK_PATH`). That file is gitignored.

## Google Sheets mode

1. Create a Google Cloud service account and download its JSON key. Share the target Sheet with the service account email.
2. Set `GOOGLE_SHEET_ID` and either `GOOGLE_SERVICE_ACCOUNT_FILE` (path to the JSON key) or `GOOGLE_SERVICE_ACCOUNT_JSON` (the JSON itself).
3. Optional: `GOOGLE_WORKSHEET_NAME` (defaults to `Submissions`).

Do not commit the key. Keep it in `.env` or a secret store.

## Docker

```bash
docker build -t form-to-sheet-demo .
docker run --rm -p 8000:8000 -e CSV_FALLBACK_PATH=/app/data/submissions.csv form-to-sheet-demo
```

## Tests

```bash
CSV_FALLBACK_PATH=/tmp/form-to-sheet-submissions.csv pytest -q
```

## License

MIT © 2026 Jack Heaney
