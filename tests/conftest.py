import os

os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("BEDROCK_KNOWLEDGE_BASE_ID", "kb-test")
os.environ.setdefault("BEDROCK_DATA_SOURCE_ID", "ds-test")
os.environ.setdefault(
    "BEDROCK_MODEL_ARN",
    "arn:aws:bedrock:us-east-1::foundation-model/test-model",
)
os.environ.setdefault("API_KEY", "test-api-key-123456789")
