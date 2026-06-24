"""LangChain LLM factory. Returns a real ChatOpenAI or a deterministic mock."""
from langchain_core.messages import AIMessage
from config import OPENAI_API_KEY, OPENAI_MODEL, USE_MOCK_LLM


MOCK_RESPONSE = (
    "## 1. Probable Root Cause\n"
    "Latency regression on `payment-service` introduced by deployment **v2.3.1** "
    "at 10:00:00Z. gRPC calls to `fraud-service` return `DEADLINE_EXCEEDED` at ~2500ms, "
    "indicating a misconfigured client deadline.\n\n"
    "## 2. Supporting Evidence\n"
    "- Log `gRPC DEADLINE_EXCEEDED calling fraud-service after 2500ms` at 10:06:45Z.\n"
    "- p95 latency jumped 140ms -> 2500ms; error rate hit ~10%.\n"
    "- `fraud-service` thread pool saturated (queue depth=128), CPU 91%.\n\n"
    "## 3. Recommended Immediate Action\n"
    "Rollback `payment-service` to **v2.3.0** and re-run smoke tests.\n\n"
    "## 4. Recommended Long-term Fix\n"
    "Externalize gRPC deadlines into config, add canary gate on p95 latency, "
    "pre-warm thread pool. Similar incident: **INC-2025-0312**."
)


class MockChatModel:
    """Drop-in stand-in for a LangChain chat model when no API key is present."""

    def invoke(self, messages):
        return AIMessage(content=MOCK_RESPONSE)


def get_llm():
    """Return a chat model with a uniform `.invoke(messages)` interface."""
    if USE_MOCK_LLM or not OPENAI_API_KEY:
        return MockChatModel()
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=OPENAI_MODEL, temperature=0.2, api_key=OPENAI_API_KEY)
