
import os
import logging
from typing import cast

from dotenv import load_dotenv
from groq import Groq
from groq.types.chat.chat_completion_message_param import ChatCompletionMessageParam

from app.schemas import ChatMessage


load_dotenv()

logger = logging.getLogger(__name__)

API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def generate_response(messages: list[ChatMessage]) -> str:

    if not API_KEY:
        raise ValueError("GROQ_API_KEY is missing from .env")

    client = Groq(api_key=API_KEY)

    formatted_messages = [
        {
            "role": message.role,
            "content": message.content
        }
        for message in messages
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=cast(list[ChatCompletionMessageParam], formatted_messages)
    )

    result = response.choices[0].message.content

    if not result:
        raise RuntimeError("Groq returned an empty response")

    logger.info("Groq response generated successfully")

    return result
