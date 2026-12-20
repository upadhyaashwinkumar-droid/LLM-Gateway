
from app.monitoring.monitor import record_request

record_request(
    provider="gemini",
    model="gemini-3.8-flash",
    latency=850.25,
    status="success"
)

record_request(
    provider="groq",
    model="openai/gpt-oss-120b",
    latency=1200.50,
    status="failed",
    error="503 Service Unavailable"
)

print("Monitoring test completed!")
