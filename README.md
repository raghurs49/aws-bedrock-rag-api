# AWS Bedrock RAG API

A production-oriented FastAPI gateway for grounded document question answering with an Amazon Bedrock vector Knowledge Base. This is an independent portfolio reference implementation by Raghu Sharma; it is not represented as client work.

## What it demonstrates

- authenticated query and ingestion endpoints
- Amazon Bedrock vector Knowledge Bases `RetrieveAndGenerate`
- S3-backed knowledge-base ingestion
- source citations and session continuity
- optional Bedrock Guardrails integration
- least-privilege task-role policy
- adaptive AWS SDK retries
- structured JSON logs suitable for CloudWatch
- non-root Docker runtime
- isolated tests with no AWS calls
- GitHub Actions lint and test checks

## Architecture

```mermaid
flowchart LR
    Client["Client or business workflow"] -->|"X-API-Key"| API["FastAPI service on ECS or App Runner"]
    API --> KB["Amazon Bedrock Knowledge Base"]
    KB --> Model["Bedrock foundation model"]
    KB --> Vector["Managed vector store"]
    Docs["Documents in Amazon S3"] --> DataSource["Knowledge-base data source"]
    DataSource --> Vector
    API --> Logs["CloudWatch JSON logs"]
    Role["Least-privilege task role"] --> API
```

The application identity and the caller credential are deliberately separate. The client authenticates to this API with an application credential; the container uses its AWS task role to reach only the configured Bedrock resources.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Container health check |
| `POST` | `/v1/query` | Grounded answer with citations |
| `POST` | `/v1/ingestion-jobs` | Synchronize the configured S3 data source |

Example query:

```bash
curl -X POST http://localhost:8080/v1/query \
  -H 'content-type: application/json' \
  -H 'x-api-key: replace-with-your-key' \
  -d '{"question":"What does the refund policy say?"}'
```

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
uvicorn aws_bedrock_rag_api.app:app --reload --port 8080
```

Run quality checks:

```bash
ruff check .
pytest --cov=aws_bedrock_rag_api
```

## AWS setup and deployment

1. Create an S3 bucket and upload the approved documents.
2. Create a Bedrock vector Knowledge Base and connect the S3 data source. The current `RetrieveAndGenerate` API is not used with the newer managed knowledge-base type.
3. Select a supported embedding model, vector store, and generation model in the same region.
4. Copy `.env.example` values into your container configuration. Store `API_KEY` in AWS Secrets Manager or SSM Parameter Store rather than source control.
5. Replace the placeholders in `infra/task-role-policy.json`, attach it to the ECS task role, and do not use static AWS access keys.
6. Build and push the container to ECR.
7. Deploy on ECS Fargate or App Runner behind TLS. For enterprise use, replace the API key with API Gateway JWT/IAM authorization and add WAF/rate limits.
8. Send application logs to CloudWatch and alert on error rate, latency, throttling, and ingestion failures.

```bash
docker build -t aws-bedrock-rag-api .
docker run --rm --env-file .env -p 8080:8080 aws-bedrock-rag-api
```

## Reliability and security decisions

- Responses use low temperature and explicitly abstain when retrieved evidence is insufficient.
- Citations are returned separately so callers can display or evaluate grounding.
- AWS SDK adaptive retries handle transient throttling without unbounded retry loops.
- The health endpoint is public; business endpoints require authentication.
- The example IAM policy targets one knowledge base and data source.
- Secrets, documents, customer data, model outputs, and AWS credentials are excluded from this repository.
- Production deployments should add request rate limits, JWT/IAM authentication, audit retention, and offline RAG evaluation datasets.

## Status

The application and tests are implemented. A real AWS deployment requires the account-specific Bedrock Knowledge Base, S3 data source, model access, vector store, IAM role, and runtime environment described above.
