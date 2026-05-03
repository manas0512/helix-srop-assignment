"""
KnowledgeAgent — answers product questions via RAG.
"""
import json
from app.agents.tools.search_docs import search_docs
from app.llm import openrouter_client


KNOWLEDGE_INSTRUCTION = """
You are the KnowledgeAgent for Helix support.
Answer user questions about Helix products using the search_docs tool.
Always cite the chunk IDs from the retrieved documents.
Be concise but helpful.
"""


from app.settings import settings


async def knowledge_agent(messages: list, tools: list) -> str:
    client = openrouter_client()
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )
    
    message = response.choices[0].message
    
    if message.tool_calls:
        # Execute the tool
        tool_call = message.tool_calls[0]
        if tool_call.function.name == 'search_docs':
            args = json.loads(tool_call.function.arguments or "{}")
            results = await search_docs(**args)
            # For simplicity, just return the results as text
            content = f"Search results: {results}"
        else:
            content = "Tool not found"
    else:
        content = message.content or ""
    
    return content
