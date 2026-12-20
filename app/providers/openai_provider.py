
import os
import logging
from typing import cast

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.schemas import ChatMessage


load_dotenv()

logger = logging.getLogger(__name__)

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")


def generate_response(messages: list[ChatMessage]) -> str:

    if not API_KEY:
        raise ValueError("OPENAI_API_KEY is missing from .env")

    client = OpenAI(api_key=API_KEY)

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
        raise RuntimeError("OpenAI returned an empty response")

    logger.info("OpenAI response generated successfully")

    return result
