from typing import Any

import boto3
from botocore.config import Config

from .config import Settings
from .models import Citation, IngestionJobResponse, QueryResponse


class BedrockService:
    def __init__(
        self,
        settings: Settings,
        runtime_client: Any | None = None,
        agent_client: Any | None = None,
    ) -> None:
        self.settings = settings
        config = Config(
            connect_timeout=3,
            read_timeout=60,
            retries={"max_attempts": 4, "mode": "adaptive"},
        )
        self.runtime_client = runtime_client or boto3.client(
            "bedrock-agent-runtime",
            region_name=settings.aws_region,
            config=config,
        )
        self.agent_client = agent_client or boto3.client(
            "bedrock-agent",
            region_name=settings.aws_region,
            config=config,
        )

    def query(self, question: str, session_id: str | None = None) -> QueryResponse:
        generation_configuration: dict[str, Any] = {
            "inferenceConfig": {
                "textInferenceConfig": {
                    "maxTokens": 900,
                    "temperature": 0.1,
                    "topP": 0.9,
                }
            },
            "promptTemplate": {
                "textPromptTemplate": (
                    "You are a grounded assistant. Answer only from the retrieved sources. "
                    "If the sources are insufficient, say you do not have enough evidence. "
                    "Do not invent facts.\n\n$search_results$\n\nQuestion: $query$"
                )
            },
        }
        if self.settings.bedrock_guardrail_id:
            generation_configuration["guardrailConfiguration"] = {
                "guardrailId": self.settings.bedrock_guardrail_id,
                "guardrailVersion": self.settings.bedrock_guardrail_version,
            }

        request: dict[str, Any] = {
            "input": {"text": question},
            "retrieveAndGenerateConfiguration": {
                "type": "KNOWLEDGE_BASE",
                "knowledgeBaseConfiguration": {
                    "knowledgeBaseId": self.settings.bedrock_knowledge_base_id,
                    "modelArn": self.settings.bedrock_model_arn,
                    "retrievalConfiguration": {
                        "vectorSearchConfiguration": {
                            "numberOfResults": self.settings.retrieval_results,
                        }
                    },
                    "generationConfiguration": generation_configuration,
                },
            },
        }
        if session_id:
            request["sessionId"] = session_id

        response = self.runtime_client.retrieve_and_generate(**request)
        citations: list[Citation] = []
        for group in response.get("citations", []):
            for ref in group.get("retrievedReferences", []):
                location = ref.get("location", {})
                uri = location.get("s3Location", {}).get("uri") or location.get(
                    "webLocation", {}
                ).get("url")
                citations.append(Citation(text=ref.get("content", {}).get("text", ""), uri=uri))
        return QueryResponse(
            answer=response["output"]["text"],
            session_id=response.get("sessionId"),
            citations=citations,
        )

    def start_ingestion(self) -> IngestionJobResponse:
        response = self.agent_client.start_ingestion_job(
            knowledgeBaseId=self.settings.bedrock_knowledge_base_id,
            dataSourceId=self.settings.bedrock_data_source_id,
            description="Triggered by aws-bedrock-rag-api",
        )
        job = response["ingestionJob"]
        return IngestionJobResponse(
            ingestion_job_id=job["ingestionJobId"],
            status=job["status"],
        )
