FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install .

USER appuser
EXPOSE 8080
CMD ["uvicorn", "aws_bedrock_rag_api.app:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
