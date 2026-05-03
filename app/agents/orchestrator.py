"""
SROP Root Orchestrator — routes to sub-agents.
"""
from app.agents.knowledge_agent import knowledge_agent
from app.agents.account_agent import account_agent
from app.llm import openrouter_client
from app.settings import settings

ROOT_INSTRUCTION = """
You are the Helix Support Concierge — a routing agent.
Call the correct specialist tool based on the user's intent.

Intent → tool:
- HOW to do something, WHAT something is, docs questions → knowledge_agent
- Their account, builds, status, usage → account_agent
- Greetings or off-topic → respond directly, no tool call

Always call a tool when intent matches. Never answer knowledge or account questions yourself.
User context will be in the system message — use it.
"""


async def root_orchestrator(messages: list) -> tuple[str, str]:
    client = openrouter_client()
    routing_messages = [{"role": "system", "content": ROOT_INSTRUCTION}, *messages]

    # Define tools for routing
    tools = [
        {
            "type": "function",
            "function": {
                "name": "knowledge_agent",
                "description": "Call the knowledge agent for product questions",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "account_agent",
                "description": "Call the account agent for account-related questions",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }
    ]
    
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=routing_messages,
        tools=tools,
        tool_choice="auto"
    )
    
    message = response.choices[0].message
    
    if message.tool_calls:
        tool_call = message.tool_calls[0]
        if tool_call.function.name == 'knowledge_agent':
            # Call knowledge agent
            agent_messages = messages + [{"role": "assistant", "content": "Routing to knowledge agent."}]
            # Add tools for knowledge agent
            knowledge_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "search_docs",
                        "description": "Search documentation for relevant chunks",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string"},
                                "k": {"type": "integer", "default": 5},
                                "product_area": {"type": "string"}
                            },
                            "required": ["query"]
                        }
                    }
                }
            ]
            content = await knowledge_agent(agent_messages, knowledge_tools)
            routed_to = "knowledge"
        elif tool_call.function.name == 'account_agent':
            agent_messages = messages + [{"role": "assistant", "content": "Routing to account agent."}]
            account_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "get_recent_builds",
                        "description": "Get recent builds for a user",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "user_id": {"type": "string"},
                                "limit": {"type": "integer", "default": 5}
                            },
                            "required": ["user_id"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get_account_status",
                        "description": "Get account status for a user",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "user_id": {"type": "string"}
                            },
                            "required": ["user_id"]
                        }
                    }
                }
            ]
            content = await account_agent(agent_messages, account_tools)
            routed_to = "account"
        else:
            content = "Unknown tool"
            routed_to = "smalltalk"
    else:
        content = message.content or ""
        routed_to = "smalltalk"
    
    return content, routed_to
