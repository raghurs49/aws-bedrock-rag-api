from aws_bedrock_rag_api.bedrock import BedrockService
from aws_bedrock_rag_api.config import Settings


class FakeClient:
    def __init__(self) -> None:
        self.request = None

    def retrieve_and_generate(self, **kwargs):
        self.request = kwargs
        return {
            "output": {"text": "The answer is grounded."},
            "sessionId": "session-42",
            "citations": [
                {
                    "retrievedReferences": [
                        {
                            "content": {"text": "Evidence"},
                            "location": {"s3Location": {"uri": "s3://bucket/doc.pdf"}},
                        }
                    ]
                }
            ],
        }

    def start_ingestion_job(self, **kwargs):
        return {"ingestionJob": {"ingestionJobId": "job-42", "status": "STARTING"}}


def settings() -> Settings:
    return Settings(
        aws_region="us-east-1",
        bedrock_knowledge_base_id="kb-1",
        bedrock_data_source_id="ds-1",
        bedrock_model_arn="arn:model",
        api_key="a-very-long-test-key",
        retrieval_results=7,
    )


def test_query_configures_retrieval_and_extracts_citations() -> None:
    client = FakeClient()
    response = BedrockService(settings(), runtime_client=client, agent_client=client).query(
        "Question"
    )
    vector = client.request["retrieveAndGenerateConfiguration"]["knowledgeBaseConfiguration"][
        "retrievalConfiguration"
    ]["vectorSearchConfiguration"]
    assert vector["numberOfResults"] == 7
    assert response.answer == "The answer is grounded."
    assert response.citations[0].uri == "s3://bucket/doc.pdf"


def test_start_ingestion_uses_control_plane_client() -> None:
    client = FakeClient()
    response = BedrockService(
        settings(), runtime_client=client, agent_client=client
    ).start_ingestion()
    assert response.ingestion_job_id == "job-42"
