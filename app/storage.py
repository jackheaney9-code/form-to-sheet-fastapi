"""Append form submissions to a Google Sheet, or to a local CSV if Google is not configured."""

from __future__ import annotations

import csv
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

FIELDS = ("received_at", "name", "email", "phone", "message")


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def google_configured() -> bool:
    has_sheet = bool(_env("GOOGLE_SHEET_ID"))
    has_file = bool(_env("GOOGLE_SERVICE_ACCOUNT_FILE"))
    has_json = bool(_env("GOOGLE_SERVICE_ACCOUNT_JSON"))
    return has_sheet and (has_file or has_json)


def csv_path() -> Path:
    return Path(_env("CSV_FALLBACK_PATH") or "data/submissions.csv")


def _load_gspread_client():
    import gspread
    from google.oauth2.service_account import Credentials

    scopes = (
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    )
    file_path = _env("GOOGLE_SERVICE_ACCOUNT_FILE")
    raw_json = _env("GOOGLE_SERVICE_ACCOUNT_JSON")
    if file_path:
        credentials = Credentials.from_service_account_file(file_path, scopes=scopes)
    else:
        credentials = Credentials.from_service_account_info(json.loads(raw_json), scopes=scopes)
    return gspread.authorize(credentials)


def append_to_google(row: dict[str, str]) -> None:
    client = _load_gspread_client()
    workbook = client.open_by_key(_env("GOOGLE_SHEET_ID"))
    worksheet_name = _env("GOOGLE_WORKSHEET_NAME") or "Submissions"
    try:
        worksheet = workbook.worksheet(worksheet_name)
    except Exception:
        worksheet = workbook.add_worksheet(title=worksheet_name, rows=100, cols=len(FIELDS))
        worksheet.append_row(list(FIELDS), value_input_option="RAW")
    if worksheet.row_values(1) != list(FIELDS):
        # Keep a predictable header if the sheet is empty.
        if not worksheet.row_values(1):
            worksheet.append_row(list(FIELDS), value_input_option="RAW")
    worksheet.append_row([row[field] for field in FIELDS], value_input_option="RAW")


def append_to_csv(row: dict[str, str], path: Path | None = None) -> Path:
    target = path or csv_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    new_file = not target.exists() or target.stat().st_size == 0
    with target.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS))
        if new_file:
            writer.writeheader()
        writer.writerow({field: row[field] for field in FIELDS})
    return target


def append_submission(payload: dict[str, Any], prefer_google: bool | None = None) -> dict[str, str]:
    row = {
        "received_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "name": str(payload.get("name", "")).strip(),
        "email": str(payload.get("email", "")).strip(),
        "phone": str(payload.get("phone", "")).strip(),
        "message": str(payload.get("message", "")).strip(),
    }
    use_google = google_configured() if prefer_google is None else prefer_google
    if use_google:
        try:
            append_to_google(row)
            return {"backend": "google", "status": "ok"}
        except Exception:
            logger.exception("Google Sheets append failed; writing to local CSV instead")
            path = append_to_csv(row)
            return {"backend": "csv", "status": "fallback", "path": str(path)}

    path = append_to_csv(row)
    return {"backend": "csv", "status": "ok", "path": str(path)}
