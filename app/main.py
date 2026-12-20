
import logging

from fastapi import FastAPI, HTTPException

from app.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse
)

from app.gateway.router import route_request


logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="SmartLLM Gateway",
    description="A multi-provider LLM gateway with fallback routing",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to SmartLLM Gateway",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "SmartLLM Gateway"
    }


@app.post(
    "/v1/chat/completions",
    response_model=ChatCompletionResponse
)
def chat_completion(request: ChatCompletionRequest):

    provider = request.model.lower()

    if provider not in ["auto", "gemini", "groq", "openai"]:
        raise HTTPException(
            status_code=400,
            detail="Supported providers: auto, gemini, groq, openai"
        )

    if provider == "auto":
        provider = "gemini"

    try:
        response, provider_name, model_name = route_request(
            provider,
            request.messages
        )

        return {
            "provider": provider_name,
            "model": model_name,
            "response": response,
            "status": "success"
        }

    except Exception:
        logging.exception("Provider request failed")

        raise HTTPException(
            status_code=502,
            detail="LLM provider request failed. Check server logs."
        )
