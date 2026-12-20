# SmartLLM Gateway

SmartLLM Gateway is a Python service that exposes a chat-completion API over Gemini, Groq, and OpenAI provider adapters. It includes a routing module with temporary-error fallback logic and a Streamlit dashboard that reads request metrics from a local CSV file.

The project demonstrates provider integration, request validation, error classification, fallback routing, and basic operational monitoring. It is an engineering project, not a claim of production readiness.

## Key features

- FastAPI endpoints for health checks and chat completions.
- Provider adapters for Gemini, Groq, and OpenAI.
- A routing module that can try providers in sequence when invoked in automatic mode.
- Classification of provider errors as temporary or permanent to decide whether the router continues.
- CSV request logging with latency, status, error, and fallback metadata.
- A Streamlit dashboard with provider filters, request statistics, latency charts, failure summaries, fallback events, and request history.
- Automated tests for router classification/fallback behavior and CSV monitoring.

## Architecture and request flow

1. A client submits a JSON request to `POST /v1/chat/completions`.
2. FastAPI validates the provider selector and the non-empty list of messages using Pydantic schemas.
3. The request handler calls the gateway router, which invokes the selected provider adapter and its SDK.
4. The router records each attempted provider call in `monitoring_logs.csv`; the API returns the selected provider, model, response text, and status.
5. The Streamlit dashboard reads that CSV and refreshes its view every 10 seconds.

There are two distinct routing paths in the current code:

- The router's internal `route_request("auto", ...)` path attempts Gemini, then Groq, then OpenAI, stopping at the first successful response or a permanent error.
- The HTTP handler currently changes the public API value `model: "auto"` to `"gemini"` before calling the router. As a result, requests sent to the public endpoint with `model: "auto"` call Gemini only; they do **not** enter the router's automatic fallback path.

## Supported providers

| Provider | Default model | Configuration |
| --- | --- | --- |
| Gemini | `gemini-3.8-flash` | `GEMINI_API_KEY`, optional `GEMINI_MODEL` |
| Groq | `llama-3.3-70b-versatile` | `GROQ_API_KEY`, optional `GROQ_MODEL` |
| OpenAI | `gpt-5.4-mini` | `OPENAI_API_KEY`, optional `OPENAI_MODEL` |

These are the defaults defined by the provider adapters. OpenAI integration is implemented, but a live OpenAI API request has not been verified.

## Provider selection and fallback behavior

The request schema's `model` field is a provider selector, not a free-form model name. The HTTP API accepts `auto`, `gemini`, `groq`, and `openai` (case-insensitive).

- Selecting `gemini`, `groq`, or `openai` explicitly calls only that provider. If it fails, the request fails; the router does not switch providers for an explicitly selected provider.
- Selecting `auto` in an HTTP request currently resolves to Gemini only, due to the request-handler behavior described above.
- When the router is called directly with `provider="auto"`, it tries providers in this order: Gemini → Groq → OpenAI. It proceeds to the next provider only when the current failure is classified as temporary. It stops on the first successful response or immediately on a permanent failure. If all three fail temporarily, it raises an error.

The direct automatic router path needs valid credentials and access for each provider it may reach. A missing credential is treated as a permanent failure and stops that fallback sequence.

## Error classification

The router classifies errors by inspecting the exception message, optional response body, exception name, and available HTTP status code. Permanent conditions are checked first.

- **Permanent:** messages indicating insufficient quota/credits, billing or payment issues, invalid credentials, authentication/authorization failures, missing or unsupported models, and HTTP `400`, `401`, `403`, or `404`. Errors not matched by a known temporary condition are also permanent.
- **Temporary:** timeout or connection errors, service-unavailable and rate-limit messages, and HTTP `408`, `409`, `429`, `500`, `502`, `503`, or `504`.

Because permanent markers are checked before status codes, a quota-related `429` is permanent even though an otherwise ordinary `429` is temporary. Temporary failures can advance the direct automatic router to the next provider; permanent failures stop it. The Gemini SDK also has its own retry configuration for selected HTTP errors before the router classifies a final exception.

## Monitoring and Streamlit dashboard

The monitoring module appends request events to `monitoring_logs.csv`. The CSV records timestamp, provider, model, latency in milliseconds, success/failure status, error text, and fallback metadata. The dashboard displays aggregate request counts and success rate, average latency, failure summaries, fallback events, and request history. Its provider filter and data view refresh every 10 seconds.

Run the API from the repository root so its relative CSV path matches the dashboard's `monitoring_logs.csv` path in the repository root. The log is local-file monitoring; it is not a centralized or distributed metrics store.

## Project structure

```text
.
├── app/
│   ├── __init__.py
│   ├── gateway/
│   │   ├── __init__.py
│   │   └── router.py                 # Provider selection, error classification, fallback
│   ├── monitoring/
│   │   ├── __init__.py
│   │   └── monitor.py                # CSV request logging
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── gemini_provider.py
│   │   ├── groq_provider.py
│   │   └── openai_provider.py
│   ├── main.py                       # FastAPI app and HTTP routes
│   └── schemas.py                    # Request and response models
├── tests/
│   ├── test_monitoring_features.py
│   └── test_router.py
├── .env.example                      # Safe template; copy to .env
├── dashboard.py                      # Streamlit monitoring dashboard
├── requirements.txt
├── test_monitor.py                   # Monitoring smoke script
├── verify_fallback.py                # Mocked fallback verification script
└── README.md
```

## Technologies used

- Python
- FastAPI and Uvicorn for the HTTP service
- Pydantic for request/response validation
- Google Gen AI, Groq, and OpenAI Python SDKs for provider calls
- Streamlit and Pandas for the dashboard and CSV analysis
- `python-dotenv` for loading local environment configuration
- Pytest for automated tests

## Installation and setup

Use Python 3.11 or newer, as required by the pinned Streamlit, Pandas, and FastAPI dependencies. From the repository root, create a virtual environment and install the pinned dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

For macOS/Linux, activate the environment with:

```bash
source .venv/bin/activate
```

Edit `.env` and add a valid API key for each provider you intend to call. Keep `.env` private; it is excluded by `.gitignore`.

## Environment variables

The repository includes [`.env.example`](.env.example) as a placeholder-only template. The provider modules read these variables at startup:

| Variable | Required when using | Default |
| --- | --- | --- |
| `GEMINI_API_KEY` | Gemini | None |
| `GEMINI_MODEL` | Optional Gemini model override | `gemini-3.8-flash` |
| `GROQ_API_KEY` | Groq | None |
| `GROQ_MODEL` | Optional Groq model override | `llama-3.3-70b-versatile` |
| `OPENAI_API_KEY` | OpenAI | None |
| `OPENAI_MODEL` | Optional OpenAI model override | `gpt-5.4-mini` |

At least the key for the explicitly selected provider is needed for an HTTP request. The public API's current `auto` setting selects Gemini, so it requires `GEMINI_API_KEY`. The router's direct automatic fallback path may use all three providers and therefore needs credentials for each provider it might reach.

## Running the FastAPI server

With the virtual environment activated and `.env` configured, start the API from the repository root:

```powershell
uvicorn app.main:app --reload
```

The service listens at `http://127.0.0.1:8000`. Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`; health checks are available at `http://127.0.0.1:8000/health`.

## API usage

The chat endpoint is `POST /v1/chat/completions`. The `messages` array must contain at least one message; each message has a `role` of `system`, `user`, or `assistant` and a string `content`.

This PowerShell example explicitly selects Groq and requires a valid `GROQ_API_KEY`:

```powershell
$body = @{
    model = "groq"
    messages = @(
        @{
            role = "user"
            content = "Explain how a Python decorator works."
        }
    )
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/v1/chat/completions" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

The successful response has this shape (the response text is generated by the provider):

```json
{
  "provider": "groq",
  "model": "llama-3.3-70b-versatile",
  "response": "<generated text>",
  "status": "success"
}
```

An unsupported provider value returns HTTP `400`. Provider request failures are logged server-side and returned as HTTP `502`.

## Running the dashboard

Start the dashboard in a separate terminal, from the repository root, with the virtual environment activated:

```powershell
streamlit run dashboard.py
```

Streamlit prints the local dashboard URL when it starts. The dashboard will show an empty-state message until the API has written monitoring events to `monitoring_logs.csv`.

## Running automated tests

From the repository root, run:

```powershell
python -m pytest -q
```

The automated tests cover error classification, mocked router fallback behavior, and CSV creation/upgrade. They do not make live provider API calls.

## Current limitations

- The public API's `model: "auto"` currently selects Gemini rather than using the router's multi-provider fallback path.
- Explicit provider selection never falls back to another provider.
- Automatic fallback is implemented and tested with mocked provider functions, but should not be interpreted as live verification of all provider accounts or models. In particular, OpenAI integration has not been live-verified.
- Monitoring is stored in a local CSV file; there is no centralized storage, retention policy, or multi-instance aggregation.
- The API does not implement authentication, authorization, or rate limiting.
- Provider availability, model access, and response quality depend on external provider accounts and services.
