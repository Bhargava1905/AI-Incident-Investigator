"""Central configuration for the Incident Investigator project."""
import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
USE_MOCK_LLM = os.getenv("USE_MOCK_LLM", "false").lower() == "true"

# Paths to mock data sources (simulating Splunk / log pipelines / Prometheus)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGS_PATH = os.path.join(BASE_DIR, "data", "logs", "application_logs.json")
METRICS_PATH = os.path.join(BASE_DIR, "data", "metrics", "service_metrics.json")
INCIDENTS_PATH = os.path.join(BASE_DIR, "data", "incidents", "historical_incidents.json")

# Vector DB
VECTOR_DB_PATH = os.getenv(
    "VECTOR_DB_PATH",
    os.path.join(BASE_DIR, "vector_store", "chroma_db"),
)
COLLECTION_NAME = "historical_incidents"
