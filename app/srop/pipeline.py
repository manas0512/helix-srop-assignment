"""
SROP entrypoint — called by the message route.

This is the core of the assignment. It ties together:
  - Loading session state from DB
  - Running the orchestrator with that state as context
  - Recording the trace
  - Persisting updated session state to DB

The route calls: result = await pipeline.run(session_id, user_message, db)
It receives: PipelineResult(content, routed_to, trace_id)

Design questions you need to answer:
  1. How do you inject SessionState into the agent so it knows the user's context?
     (system prompt injection)
  2. How do you determine WHICH sub-agent handled the turn?
  3. What is your timeout strategy?
  4. If the DB write fails after the LLM responds, what do you do?
"""
import uuid
from dataclasses import dataclass
import time

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models import Session as DBSession, Message as DBMessage, AgentTrace, User
from app.srop.state import SessionState
from app.agents.orchestrator import root_orchestrator


@dataclass
class PipelineResult:
    content: str
    routed_to: str
    trace_id: str


async def run(session_id: str, user_message: str, db: AsyncSession) -> PipelineResult:
    trace_id = str(uuid.uuid4())
    start_time = time.time()
    
    # Load session and state
    session_query = select(DBSession).where(DBSession.session_id == session_id)
    session_result = await db.execute(session_query)
    db_session = session_result.scalar_one_or_none()
    if not db_session:
        raise ValueError(f"Session {session_id} not found")
    
    state = SessionState.from_db_dict(db_session.state)
    
    # Load message history
    messages_query = select(DBMessage).where(DBMessage.session_id == session_id).order_by(DBMessage.created_at)
    messages_result = await db.execute(messages_query)
    db_messages = messages_result.scalars().all()
    
    # Build messages for LLM
    messages = [
        {
            "role": "system",
            "content": (
                "You are the Helix Support Concierge. "
                f"User context: user_id={state.user_id}, plan_tier={state.plan_tier}, "
                f"last_agent={state.last_agent}, turn_count={state.turn_count}"
            ),
        }
    ]
    
    for db_msg in db_messages:
        role = "user" if db_msg.role == "user" else "assistant"
        messages.append({"role": role, "content": db_msg.content})
    
    # Add new user message
    messages.append({"role": "user", "content": user_message})
    
    # Run the orchestrator
    content, routed_to = await root_orchestrator(messages)
    
    # Update state
    state.last_agent = routed_to
    state.turn_count += 1
    
    # Save new message
    new_db_message = DBMessage(
        message_id=str(uuid.uuid4()),
        session_id=session_id,
        role="assistant",
        content=content,
        trace_id=trace_id
    )
    db.add(new_db_message)
    
    # Update session state
    db_session.state = state.to_db_dict()
    
    # Create trace
    latency_ms = int((time.time() - start_time) * 1000)
    trace = AgentTrace(
        trace_id=trace_id,
        session_id=session_id,
        routed_to=routed_to,
        tool_calls=[],  # TODO: extract from agents
        retrieved_chunk_ids=["helix_docs"] if routed_to == "knowledge" else [],
        latency_ms=latency_ms
    )
    db.add(trace)
    
    await db.commit()
    
    return PipelineResult(content=content, routed_to=routed_to, trace_id=trace_id)
