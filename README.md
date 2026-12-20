# SmartLLM Gateway

SmartLLM Gateway is a FastAPI service for sending chat-completion requests to Gemini, Groq, or OpenAI. It also includes a Streamlit dashboard for viewing provider request metrics and fallback events.

## Requirements

- Python 3.10 or later
- An API key for at least one supported provider

## Setup

From the repository root, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the repository root and add the API keys for the providers you want to use:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
GROQ_API_KEY=your-groq-api-key
OPENAI_API_KEY=your-openai-api-key
```

Only the key for the provider you intend to call is required. Model names can optionally be overridden with `GEMINI_MODEL`, `GROQ_MODEL`, and `OPENAI_MODEL`. Defaults are `gemini-3.8-flash`, `llama-3.3-70b-versatile`, and `gpt-5.4-mini`, respectively.

## Run the API

Start the FastAPI server from the repository root:

```powershell
uvicorn app.main:app --reload
```

The service is available at `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`; the health endpoint is `http://127.0.0.1:8000/health`.

Send a chat-completion request:

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/chat/completions `
  -H "Content-Type: application/json" `
  -d "{\"model\":\"groq\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello!\"}]}"
```

The `model` field selects a provider: `gemini`, `groq`, or `openai`. It defaults to `auto`; in the HTTP endpoint, `auto` currently selects Gemini. The routing module also contains temporary-error fallback logic for automatic routing; permanent provider errors stop fallback attempts.

## Run the dashboard

In another terminal with the virtual environment activated:

```powershell
streamlit run dashboard.py
```

The dashboard reads `monitoring_logs.csv` from the repository root, where the API records request latency, provider status, errors, and fallback events.

## Tests

Run the test suite from the repository root:

```powershell
python -m pytest -q
```
