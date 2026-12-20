
import pytest
import csv

import app.gateway.router as router


# Test error classification

def test_503_is_temporary():
    error = RuntimeError("503 Service Unavailable")
    assert router.classify_error(error) == "temporary"


def test_429_rate_limit_is_temporary():
    error = RuntimeError("429 rate limit exceeded")
    assert router.classify_error(error) == "temporary"


def test_no_credits_is_permanent():
    error = RuntimeError("429 You have no credits remaining")
    assert router.classify_error(error) == "permanent"


def test_404_is_permanent():
    error = RuntimeError("404 model_not_found")
    assert router.classify_error(error) == "permanent"


# Test fallback routing

def test_gemini_to_groq_fallback(monkeypatch, tmp_path):
    import app.monitoring.monitor as monitor
    monkeypatch.setattr(monitor, "LOG_FILE", str(tmp_path / "events.csv"))

    def fail_gemini(messages):
        raise RuntimeError("503 Gemini unavailable")

    def succeed_groq(messages):
        return "Groq response"

    monkeypatch.setattr(router, "generate_gemini", fail_gemini)
    monkeypatch.setattr(router, "generate_groq", succeed_groq)

    response, provider, model = router.route_request("auto", [])

    assert provider == "groq"
    assert model == router.GROQ_MODEL
    assert response == "Groq response"
    with open(monitor.LOG_FILE, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert rows[0]["fallback"] == "yes"
    assert rows[0]["fallback_to"] == "groq"
    assert rows[1]["fallback"] == ""


def test_complete_fallback(monkeypatch, tmp_path):
    import app.monitoring.monitor as monitor
    monkeypatch.setattr(monitor, "LOG_FILE", str(tmp_path / "events.csv"))

    def fail_provider(messages):
        raise RuntimeError("503 Service unavailable")

    def succeed_openai(messages):
        return "OpenAI response"

    monkeypatch.setattr(router, "generate_gemini", fail_provider)
    monkeypatch.setattr(router, "generate_groq", fail_provider)
    monkeypatch.setattr(router, "generate_openai", succeed_openai)

    response, provider, model = router.route_request("auto", [])

    assert provider == "openai"
    assert model == router.OPENAI_MODEL
    assert response == "OpenAI response"
    with open(monitor.LOG_FILE, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [row["fallback_to"] for row in rows] == ["groq", "openai", ""]


def test_permanent_error_stops_fallback(monkeypatch):

    def fail_gemini(messages):
        raise RuntimeError("Invalid API key")

    def should_not_run(messages):
        pytest.fail("Fallback should not continue")

    monkeypatch.setattr(router, "generate_gemini", fail_gemini)
    monkeypatch.setattr(router, "generate_groq", should_not_run)
    monkeypatch.setattr(router, "generate_openai", should_not_run)

    with pytest.raises(RuntimeError):
        router.route_request("auto", [])


def test_all_providers_fail(monkeypatch):

    def fail_provider(messages):
        raise RuntimeError("503 Service unavailable")

    monkeypatch.setattr(router, "generate_gemini", fail_provider)
    monkeypatch.setattr(router, "generate_groq", fail_provider)
    monkeypatch.setattr(router, "generate_openai", fail_provider)

    with pytest.raises(RuntimeError, match="All providers failed"):
        router.route_request("auto", [])
