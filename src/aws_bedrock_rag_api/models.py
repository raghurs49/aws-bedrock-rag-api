from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4_000)
    session_id: str | None = Field(default=None, max_length=256)


class Citation(BaseModel):
    text: str
    uri: str | None = None


class QueryResponse(BaseModel):
    answer: str
    session_id: str | None = None
    citations: list[Citation] = Field(default_factory=list)


class IngestionJobResponse(BaseModel):
    ingestion_job_id: str
    status: str


class HealthResponse(BaseModel):
    status: str = "ok"
