
import os
import logging

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.schemas import ChatMessage


load_dotenv()

logger = logging.getLogger(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def generate_response(messages: list[ChatMessage]) -> str:

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing from .env")

    retry_options = types.HttpRetryOptions(
        attempts=3,
        initial_delay=2.0,
        max_delay=10.0,
        exp_base=2.0,
        jitter=1.0,
        http_status_codes=[408, 429, 500, 502, 503, 504]
    )

    client = genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(
            retry_options=retry_options
        )
    )

    system_messages = []
    conversation = []

    for message in messages:

        if message.role == "system":
            system_messages.append(message.content)

        else:
            role = "model" if message.role == "assistant" else "user"

            conversation.append(
                types.Content(
                    role=role,
                    parts=[
                        types.Part.from_text(text=message.content)
                    ]
                )
            )

    config = types.GenerateContentConfig(
        system_instruction="\n".join(system_messages) or None
    )

    response = client.models.generate_content(
        model=MODEL,
        contents=conversation,
        config=config
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response")

    logger.info("Gemini response generated successfully")

    return response.text
