from __future__ import annotations

import os
import re
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse

from app.storage import append_submission, google_configured

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

app = FastAPI(
    title="Form to Sheet demo",
    description="Portfolio sample: append a form submission to Google Sheets, or to a local CSV when credentials are not set.",
    version="0.1.0",
)


def _validate(name: str, email: str, message: str) -> str | None:
    if not name.strip() or not email.strip() or not message.strip():
        return "Name, email, and message are required."
    if not EMAIL_RE.match(email.strip()):
        return "Please provide a valid email address."
    return None


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "backend": "google" if google_configured() else "csv",
    }


@app.post("/submit")
async def submit_json(request: Request):
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        payload = await request.json()
    else:
        form = await request.form()
        payload = dict(form)
    name = str(payload.get("name", ""))
    email = str(payload.get("email", ""))
    message = str(payload.get("message", ""))
    error = _validate(name, email, message)
    if error:
        return JSONResponse({"ok": False, "error": error}, status_code=400)
    result = append_submission(payload)
    return {"ok": True, **result}


@app.post("/submit-form")
async def submit_form(
    name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    message: Annotated[str, Form()],
    phone: Annotated[str, Form()] = "",
):
    error = _validate(name, email, message)
    if error:
        return HTMLResponse(_page(error=error, values={"name": name, "email": email, "phone": phone, "message": message}), status_code=400)
    result = append_submission({"name": name, "email": email, "phone": phone, "message": message})
    note = "Saved to the local CSV fallback." if result["backend"] == "csv" else "Saved to the configured Google Sheet."
    return HTMLResponse(_page(success=note))


@app.get("/", response_class=HTMLResponse)
def index():
    return _page()


def _page(success: str = "", error: str = "", values: dict[str, str] | None = None) -> str:
    values = values or {}
    backend = "Google Sheet" if google_configured() else "local CSV fallback (no Google credentials configured)"
    alert = ""
    if success:
        alert = f'<p class="ok">{_escape(success)}</p>'
    if error:
        alert = f'<p class="err">{_escape(error)}</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Form to Sheet demo</title>
  <style>
    body {{ font-family: Georgia, serif; background:#f6f1e8; color:#1c241c; margin:0; }}
    main {{ max-width: 36rem; margin: 0 auto; padding: 2rem 1rem 4rem; }}
    label {{ display:block; margin:.75rem 0 .25rem; }}
    input, textarea {{ width:100%; box-sizing:border-box; padding:.5rem; font: inherit; }}
    button {{ margin-top:1rem; background:#1d3d2f; color:#fbf8f1; border:0; padding:.6rem 1.1rem; }}
    .ok {{ color:#1d3d2f; }}
    .err {{ color:#8a1c1c; }}
    .note {{ color:#5c675c; font-size:.95rem; }}
  </style>
</head>
<body>
  <main>
    <h1>Form to Sheet demo</h1>
    <p class="note">Portfolio sample. Submissions are appended to a { _escape(backend) }. This form does not send mail.</p>
    {alert}
    <form method="post" action="/submit-form">
      <label for="name">Name</label>
      <input id="name" name="name" required value="{_escape(values.get('name', ''))}"/>
      <label for="email">Email</label>
      <input id="email" name="email" type="email" required value="{_escape(values.get('email', ''))}"/>
      <label for="phone">Phone (optional)</label>
      <input id="phone" name="phone" value="{_escape(values.get('phone', ''))}"/>
      <label for="message">Message</label>
      <textarea id="message" name="message" rows="5" required>{_escape(values.get('message', ''))}</textarea>
      <button type="submit">Submit</button>
    </form>
  </main>
</body>
</html>"""


def _escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), reload=False)
