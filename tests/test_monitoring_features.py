import csv

import app.monitoring.monitor as monitor


def test_missing_and_empty_csv_get_header_and_event(monkeypatch, tmp_path):
    path = tmp_path / "monitor.csv"
    monkeypatch.setattr(monitor, "LOG_FILE", str(path))
    monitor.record_request("gemini", "model-a", 12.34, "success")
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1
    assert rows[0]["latency_ms"] == "12.34"
    assert rows[0]["fallback"] == ""


def test_legacy_csv_upgrade_preserves_history(monkeypatch, tmp_path):
    path = tmp_path / "monitor.csv"
    path.write_text(
        "timestamp,provider,model,latency_ms,status,error\n"
        "2026-01-01T00:00:00,gemini,m,5,success,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(monitor, "LOG_FILE", str(path))
    monitor.record_request("groq", "n", 7, "failed", "timeout", "yes", "openai")
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 2
    assert rows[0]["provider"] == "gemini"
    assert rows[1]["fallback_to"] == "openai"
