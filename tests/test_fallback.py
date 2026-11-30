from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_health_and_csv_fallback(tmp_path, monkeypatch):
    csv_file = tmp_path / "submissions.csv"
    monkeypatch.delenv("GOOGLE_SHEET_ID", raising=False)
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_FILE", raising=False)
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)
    monkeypatch.setenv("CSV_FALLBACK_PATH", str(csv_file))

    from app.main import app

    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["backend"] == "csv"

    missing = client.post("/submit", json={"name": "Ada", "email": "bad", "message": "Hi"})
    assert missing.status_code == 400

    ok = client.post(
        "/submit",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "phone": "905-555-0148", "message": "Please call back."},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["ok"] is True
    assert body["backend"] == "csv"
    text = csv_file.read_text(encoding="utf-8")
    assert "Ada Lovelace" in text
    assert "ada@example.com" in text
    assert "Please call back." in text
