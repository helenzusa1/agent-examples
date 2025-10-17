# pip install azure-ai-projects azure-monitor-opentelemetry opentelemetry-instrumentation-openai-v2
# pip install azure-ai-projects azure-identity
# pip install azure-monitor-opentelemetry opentelemetry-sdk
# pip install azure-core-tracing-opentelemetry opentelemetry-exporter-otlp opentelemetry-sdk

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.monitor.opentelemetry import configure_azure_monitor
#from azure.ai.projects.evaluation import AgentEvaluationRequest
from dotenv import load_dotenv
import logging
import os

# Load environment variables
load_dotenv()

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Foundry project client
project_client = AIProjectClient(
    credential=DefaultAzureCredential(),
    endpoint="https://mcp-snippy-resource.services.ai.azure.com/api/projects/mcp-snippy",
)

# Configure tracing with Application Insights
connection_string = project_client.telemetry.get_application_insights_connection_string()
configure_azure_monitor(connection_string=connection_string)

from opentelemetry import trace
tracer = trace.get_tracer(__name__)

from azure.ai.agents.telemetry import AIAgentsInstrumentor
AIAgentsInstrumentor().instrument()

with tracer.start_as_current_span("example-tracing"):
    agent = project_client.agents.create_agent(
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="Agent-news",
        instructions="You are a helpful assistant"
    )
    thread = project_client.agents.threads.create()
    message = project_client.agents.messages.create(
        thread_id=thread.id, role="user", content="Get today's top 3 news from MSN"
    )
    run = project_client.agents.runs.create_and_process(thread_id=thread.id, agent_id=agent.id)