"""
AccountAgent — handles user account queries.
"""
import json
from app.agents.tools.account_tools import get_recent_builds, get_account_status
from app.llm import openrouter_client


ACCOUNT_INSTRUCTION = """
You are the AccountAgent for Helix support.
Answer user questions about their account, builds, and usage using the provided tools.
Be helpful and provide specific details.
"""


from app.settings import settings


async def account_agent(messages: list, tools: list) -> str:
    client = openrouter_client()
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    message = response.choices[0].message
    
    if message.tool_calls:
        tool_call = message.tool_calls[0]
        if tool_call.function.name == 'get_recent_builds':
            args = json.loads(tool_call.function.arguments or "{}")
            results = await get_recent_builds(**args)
            content = f"Recent builds: {results}"
        elif tool_call.function.name == 'get_account_status':
            args = json.loads(tool_call.function.arguments or "{}")
            results = await get_account_status(**args)
            content = f"Account status: {results}"
        else:
            content = "Tool not found"
    else:
        content = message.content or ""
    
    return content
