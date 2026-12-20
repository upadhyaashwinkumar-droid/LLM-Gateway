import csv

from fastapi.testclient import TestClient

import app.gateway.router as router
import app.main as main
import app.monitoring.monitor as monitor


def test_http_auto_uses_fallback_and_logs_attempts(monkeypatch, tmp_path):
    monkeypatch.setattr(monitor, "LOG_FILE", str(tmp_path / "requests.csv"))
    attempted = []

    def unavailable_gemini(messages):
        attempted.append("gemini")
        raise RuntimeError("503 Gemini unavailable")

    def available_groq(messages):
        attempted.append("groq")
        return "mocked Groq response"

    def unexpected_openai(messages):
        raise AssertionError("OpenAI should not be attempted after Groq succeeds")

    monkeypatch.setattr(router, "generate_gemini", unavailable_gemini)
    monkeypatch.setattr(router, "generate_groq", available_groq)
    monkeypatch.setattr(router, "generate_openai", unexpected_openai)

    response = TestClient(main.app).post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hello"}]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "provider": "groq",
        "model": router.GROQ_MODEL,
        "response": "mocked Groq response",
        "status": "success",
    }
    assert attempted == ["gemini", "groq"]
    with open(monitor.LOG_FILE, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [(row["provider"], row["status"], row["fallback"], row["fallback_to"]) for row in rows] == [
        ("gemini", "failed", "yes", "groq"),
        ("groq", "success", "", ""),
    ]


def test_http_explicit_provider_does_not_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(monitor, "LOG_FILE", str(tmp_path / "requests.csv"))
    attempted = []

    def fail_groq(messages):
        attempted.append("groq")
        raise RuntimeError("503 Groq unavailable")

    def unexpected_provider(messages):
        raise AssertionError("Explicit selection must not try another provider")

    monkeypatch.setattr(router, "generate_groq", fail_groq)
    monkeypatch.setattr(router, "generate_gemini", unexpected_provider)
    monkeypatch.setattr(router, "generate_openai", unexpected_provider)

    response = TestClient(main.app).post(
        "/v1/chat/completions",
        json={"model": "groq", "messages": [{"role": "user", "content": "hello"}]},
    )

    assert response.status_code == 502
    assert attempted == ["groq"]
