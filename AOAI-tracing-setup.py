#pip install azure-ai-projects azure-monitor-opentelemetry opentelemetry-instrumentation-openai-v2
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.monitor.opentelemetry import configure_azure_monitor
from opentelemetry.instrumentation.openai_v2 import OpenAIInstrumentor
import logging
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Instrument OpenAI SDK for tracing
OpenAIInstrumentor().instrument()

# Use DefaultAzureCredential for authentication
credential = DefaultAzureCredential()

# Initialize AI Foundry project client
project_client = AIProjectClient(
    credential=credential,
    endpoint="https://mcp-snippy-resource.services.ai.azure.com/api/projects/mcp-snippy",
)

# Configure Azure Monitor tracing
connection_string = project_client.telemetry.get_application_insights_connection_string()
configure_azure_monitor(connection_string=connection_string)

# Get OpenAI client from Foundry project
client = project_client.get_openai_client()

# Make a traced request
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Hello, world!"}],
)
print(response)