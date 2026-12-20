
import app.gateway.router as router
from app.schemas import ChatMessage


def fake_gemini_failure(messages):
    raise RuntimeError("503 Gemini temporarily unavailable")


def fake_groq_failure(messages):
    raise RuntimeError("503 Groq temporarily unavailable")


def fake_openai_success(messages):
    return "Hello from simulated OpenAI fallback!"


router.generate_gemini = fake_gemini_failure
router.generate_groq = fake_groq_failure
router.generate_openai = fake_openai_success


messages = [
    ChatMessage(
        role="user",
        content="Explain Python decorators."
    )
]


response, provider, model = router.route_request(
    "auto",
    messages
)


print("\n--- COMPLETE FALLBACK TEST ---")
print("Provider:", provider)
print("Model:", model)
print("Response:", response)


assert provider == "openai"
assert model == router.OPENAI_MODEL
assert response == "Hello from simulated OpenAI fallback!"

print("\nSUCCESS: Gemini -> Groq -> OpenAI fallback verified!")
