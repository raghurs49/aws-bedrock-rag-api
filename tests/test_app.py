from fastapi.testclient import TestClient

from aws_bedrock_rag_api.app import app, get_bedrock_service
from aws_bedrock_rag_api.models import Citation, IngestionJobResponse, QueryResponse


class FakeBedrockService:
    def query(self, question: str, session_id: str | None = None) -> QueryResponse:
        return QueryResponse(
            answer=f"Grounded answer for: {question}",
            session_id=session_id or "session-1",
            citations=[Citation(text="Supporting evidence", uri="s3://docs/source.pdf")],
        )

    def start_ingestion(self) -> IngestionJobResponse:
        return IngestionJobResponse(ingestion_job_id="job-1", status="STARTING")


app.dependency_overrides[get_bedrock_service] = lambda: FakeBedrockService()
client = TestClient(app)


def test_health_is_public() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_query_requires_api_key() -> None:
    response = client.post("/v1/query", json={"question": "What is the policy?"})
    assert response.status_code == 401


def test_query_returns_grounded_response_and_citations() -> None:
    response = client.post(
        "/v1/query",
        headers={"x-api-key": "test-api-key-123456789"},
        json={"question": "What is the policy?"},
    )
    assert response.status_code == 200
    assert response.json()["citations"][0]["uri"] == "s3://docs/source.pdf"


def test_ingestion_job_is_accepted() -> None:
    response = client.post(
        "/v1/ingestion-jobs",
        headers={"x-api-key": "test-api-key-123456789"},
    )
    assert response.status_code == 202
    assert response.json()["ingestion_job_id"] == "job-1"
