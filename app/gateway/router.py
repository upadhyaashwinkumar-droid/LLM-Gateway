import time

from app.monitoring.monitor import record_request

import logging

from app.providers.gemini_provider import (
    generate_response as generate_gemini,
    MODEL as GEMINI_MODEL
)

from app.providers.groq_provider import (
    generate_response as generate_groq,
    MODEL as GROQ_MODEL
)

from app.providers.openai_provider import (
    generate_response as generate_openai,
    MODEL as OPENAI_MODEL
)


logger = logging.getLogger(__name__)


def classify_error(error):

    # Collect useful error information from different SDKs
    error_text = str(error).lower()

    body = getattr(error, "body", None)
    if body is not None:
        error_text += " " + str(body).lower()

    error_text += " " + error.__class__.__name__.lower()

    status = getattr(error, "status_code", None)

    if status is None:
        code = getattr(error, "code", None)
        if isinstance(code, int):
            status = code

    # Check permanent errors first.
    permanent_markers = [
        "insufficient_quota",
        "no credits remaining",
        "out of credits",
        "exceeded your current quota",
        "billing",
        "payment required",
        "invalid_api_key",
        "authentication",
        "unauthorized",
        "permission denied",
        "model_not_found",
        "invalid_request_error",
        "unsupported model"
    ]

    if any(marker in error_text for marker in permanent_markers):
        return "permanent"

    if status in [400, 401, 403, 404]:
        return "permanent"

    # Connection and timeout failures are temporary.
    temporary_markers = [
        "timeout",
        "connectionerror",
        "connection error",
        "temporarily unavailable",
        "service unavailable",
        "rate limit",
        "503",
        "502",
        "504"
    ]

    if any(marker in error_text for marker in temporary_markers):
        return "temporary"

    if status in [408, 409, 429, 500, 502, 503, 504]:
        return "temporary"

    return "permanent"



def route_request(provider, messages):

    providers = {
        "gemini": (generate_gemini, GEMINI_MODEL),
        "groq": (generate_groq, GROQ_MODEL),
        "openai": (generate_openai, OPENAI_MODEL)
    }

    # Manual provider selection
    if provider != "auto":

        function, model = providers[provider]

        start_time = time.perf_counter()

        try:
            response = function(messages)

            latency = (time.perf_counter() - start_time) * 1000

            record_request(
                provider,
                model,
                latency,
                "success"
            )

            return response, provider, model

        except Exception as error:

            latency = (time.perf_counter() - start_time) * 1000

            record_request(
                provider,
                model,
                latency,
                "failed",
                error
            )

            raise

    # Automatic fallback
    provider_order = list(providers.items())
    for index, (name, (function, model)) in enumerate(provider_order):

        start_time = time.perf_counter()

        try:
            logger.info("Trying provider: %s", name)

            response = function(messages)

            latency = (time.perf_counter() - start_time) * 1000

            record_request(
                name,
                model,
                latency,
                "success"
            )

            logger.info("Provider succeeded: %s", name)

            return response, name, model

        except Exception as error:

            latency = (time.perf_counter() - start_time) * 1000

            error_type = classify_error(error)
            will_fallback = error_type == "temporary" and index + 1 < len(provider_order)
            next_provider = provider_order[index + 1][0] if will_fallback else ""
            record_request(
                name, model, latency, "failed", error,
                fallback="yes" if will_fallback else "no",
                fallback_to=next_provider
            )

            if error_type == "permanent":

                logger.error(
                    "%s failed with a permanent error: %s",
                    name,
                    error
                )

                raise

            logger.warning(
                "%s failed temporarily: %s",
                name,
                error
            )

    raise RuntimeError(
        "All providers failed due to temporary errors."
    )

