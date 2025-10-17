import time
import json

from azure.ai.agents.models import (
    MessageTextContent,
    ListSortOrder,
    McpTool,
    RequiredMcpToolCall,
    SubmitToolApprovalAction,
    ToolApproval
)
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

# Setup MCP tool
mcp_tool = McpTool(
    server_label="github",
    server_url="https://gitmcp.io/Azure/azure-rest-api-specs",
    allowed_tools=[],
)

project_client = AIProjectClient(
    endpoint="https://mcp-snippy-resource.services.ai.azure.com/api/projects/mcp-snippy",
    credential=DefaultAzureCredential()
)

with project_client:
    agent = project_client.agents.create_agent(
        model="gpt-4o-mini",
        name="agent-github",
        instructions=(
            "You are a helpful assistant. Use the tools provided to answer the user's "
            "questions. Be sure to cite your sources."
        ),
        tools=mcp_tool.definitions
    )
    print(f"Created agent, agent ID: {agent.id}")

    thread = project_client.agents.threads.create()
    print(f"Created thread, thread ID: {thread.id}")

    # Get user input dynamically
    user_question = input("\n🧠 Ask a question: ")

    message = project_client.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content=user_question
    )
    print(f"Created message, message ID: {message.id}")

    mcp_tool.update_headers("SuperSecret", "123456")

    run = project_client.agents.runs.create(
        thread_id=thread.id,
        agent_id=agent.id
    )

    while run.status in ["queued", "in_progress", "requires_action"]:
        time.sleep(1)
        agents_client = project_client.agents
        run = agents_client.runs.get(thread_id=thread.id, run_id=run.id)

        if run.status == "requires_action" and isinstance(run.required_action, SubmitToolApprovalAction):
            tool_calls = run.required_action.submit_tool_approval.tool_calls
            if not tool_calls:
                print("No tool calls provided - cancelling run")
                agents_client.runs.cancel(thread_id=thread.id, run_id=run.id)
                break

            tool_approvals = []
            for tool_call in tool_calls:
                if isinstance(tool_call, RequiredMcpToolCall):
                    try:
                        print(f"Approving tool call: {tool_call}")
                        tool_approvals.append(
                            ToolApproval(
                                tool_call_id=tool_call.id,
                                approve=True,
                                headers=mcp_tool.headers,
                            )
                        )
                    except Exception as e:
                        print(f"Error approving tool_call {tool_call.id}: {e}")

            print(f"tool_approvals: {tool_approvals}")
            if tool_approvals:
                agents_client.runs.submit_tool_outputs(
                    thread_id=thread.id,
                    run_id=run.id,
                    tool_approvals=tool_approvals
                )

        print(f"Current run status: {run.status}")

    # Retrieve the generated response:
    messages = agents_client.messages.list(thread_id=thread.id)
    print("\nConversation:")
    print("-" * 50)

    # Show last user + assistant message in correct order: USER first, then ASSISTANT
    
    messages_list = list(messages)
    last_two = messages_list[-2:]
    last_two_sorted = sorted(last_two, key=lambda m: m.role == "assistant")  # USER first

    for msg in last_two_sorted:
        if msg.text_messages:
            last_text = msg.text_messages[-1]
            print(f"{msg.role.upper()}: {last_text.text.value}")
    print("-" * 50)

    project_client.agents.delete_agent(agent.id)
    print(f"Deleted agent, agent ID: {agent.id}")