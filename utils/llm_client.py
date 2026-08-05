"""LLM factory with explicit offline and production modes."""

from langchain_core.messages import AIMessage

from config import get_settings

MOCK_RESPONSE = """## 1. Incident Timeline
- 10:00 UTC — payment-service v2.3.1 deployed.
- 10:06 UTC — fraud-service calls began timing out.
- 10:07 UTC — P1 latency alert triggered.

## 2. Probable Root Cause
The evidence is consistent with a latency regression after deployment **v2.3.1**.
gRPC calls to `fraud-service` returned `DEADLINE_EXCEEDED` at about 2500 ms.

## 3. Supporting Evidence
- The application log records a gRPC deadline error.
- p95 latency and error rate rose sharply after the deployment.
- Historical incident `INC-2025-0312` describes a similar failure mode.

## 4. Deployment Impact Assessment
The close timing and matching timeout change make v2.3.1 a likely contributor.
This remains a hypothesis until rollback or controlled comparison confirms it.

## 5. Recommended Immediate Action
Rollback payment-service to **v2.3.0**, monitor latency/error rate, and run smoke tests.

## 6. Recommended Long-term Fix
Externalize gRPC deadlines, add canary SLO gates, and test dependency saturation
behavior before release."""


class MockChatModel:
    """Deterministic stand-in used in local development and tests."""

    def invoke(self, messages):
        return AIMessage(content=MOCK_RESPONSE)


def get_llm():
    settings = get_settings()
    if settings.use_mock_llm:
        return MockChatModel()
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY must be configured when USE_MOCK_LLM=false")

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.openai_model,
        temperature=0.1,
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
