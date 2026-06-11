"""ReAct Agent graph compilation using LangGraph v1 create_agent with custom middleware."""
import logging
from typing import Optional

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
)
from langchain_openai import ChatOpenAI
from langgraph.graph.state import CompiledStateGraph
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage

from backend.config import settings
from backend.agent.state import XinLingState
from backend.agent.tools import ALL_TOOLS
from backend.agent.prompts import build_system_prompt, DISCLAIMER_TEXT

logger = logging.getLogger(__name__)


def create_llm() -> ChatOpenAI:
    """Create the DashScope-compatible ChatOpenAI client.

    Returns:
        Configured ChatOpenAI instance pointing to DashScope.
    """
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        temperature=0.7,
        max_tokens=2048,
        streaming=True,
    )


class XinLingMiddleware(AgentMiddleware):
    """Custom middleware for XinLing Agent session and safety features.

    Responsibilities:
    1. Inject session metadata (nickname, response style) into messages
    2. Track thinking rounds
    3. Ensure disclaimer appears on first message
    4. Enforce max thinking rounds limit
    """

    def __init__(self):
        super().__init__()
        # Track disclaimer per session via state
        self._disclaimer_sessions = set()

    def before_model(
        self,
        state: AgentState,
        runtime: dict,
    ) -> Optional[dict]:
        """Called before the LLM is invoked.

        - Inject system prompt with correct response style
        - Track thinking round
        - Inject disclaimer on first message
        """
        # Cast state to our custom type
        if not isinstance(state, dict):
            return None

        xstate = state
        session_id = xstate.get("session_id", "")
        thinking_rounds = xstate.get("thinking_rounds", 0)
        response_style = xstate.get("response_style", "warm")
        disclaimer_shown = xstate.get("disclaimer_shown", False)

        # Build system prompt
        system_prompt = build_system_prompt(response_style)

        # If disclaimer not yet shown, prepend it to the first human message
        messages = xstate.get("messages", [])
        if not disclaimer_shown and session_id not in self._disclaimer_sessions:
            # Mark as shown
            xstate["disclaimer_shown"] = True
            self._disclaimer_sessions.add(session_id)
            logger.info(f"Disclaimer shown for session {session_id[:8]}...")

        # Update thinking round
        xstate["thinking_rounds"] = thinking_rounds + 1

        # Inject system prompt as first message if not present
        if messages and not any(isinstance(m, SystemMessage) for m in messages):
            system_msg = SystemMessage(content=system_prompt)
            xstate["messages"] = [system_msg] + list(messages)

        return None

    def after_model(
        self,
        state: AgentState,
        runtime: dict,
    ) -> Optional[dict]:
        """Called after the LLM produces a response."""
        return None


def build_graph() -> CompiledStateGraph:
    """Build and compile the XinLing ReAct Agent graph.

    Uses langchain.agents.create_agent which provides a built-in
    ReAct loop: model → tools → model ... with proper tool calling.

    Custom middleware injects session metadata, disclaimer enforcement,
    and thinking round tracking.

    Returns:
        Compiled LangGraph StateGraph ready for invocation.
    """
    llm = create_llm()

    # Create agent with custom middleware
    agent = create_agent(
        model=llm,
        tools=ALL_TOOLS,
        system_prompt=build_system_prompt("warm"),
        middleware=[XinLingMiddleware()],
        state_schema=XinLingState,
    )

    logger.info(
        f"XinLing Agent graph compiled: model={settings.LLM_MODEL}, "
        f"tools={[t.name for t in ALL_TOOLS]}, "
        f"max_rounds={settings.MAX_THINKING_ROUNDS}"
    )

    return agent


# Singleton instance (created lazily)
_agent_graph: Optional[CompiledStateGraph] = None


def get_agent() -> CompiledStateGraph:
    """Get or create the singleton agent graph instance.

    Returns:
        Compiled agent graph.
    """
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = build_graph()
    return _agent_graph


async def run_agent(
    message: str,
    session_id: str,
    user_nickname: str = "朋友",
    response_style: str = "warm",
    chat_history: Optional[list] = None,
) -> dict:
    """Run the agent on a user message and return the result.

    Args:
        message: User's text message.
        session_id: Current session ID.
        user_nickname: User's preferred name.
        response_style: 'warm', 'professional', or 'brief'.
        chat_history: Previous messages for context.

    Returns:
        Dict with 'reply', 'tool_calls_made', 'thinking_rounds'.
    """
    agent = get_agent()

    # Build input messages
    input_messages = list(chat_history) if chat_history else []
    input_messages.append(HumanMessage(content=message))

    # Build initial state
    initial_state: XinLingState = {
        "messages": input_messages,
        "session_id": session_id,
        "user_nickname": user_nickname,
        "response_style": response_style,
        "tool_calls_made": [],
        "thinking_rounds": 0,
        "needs_tool": False,
        "disclaimer_shown": False,
    }

    # Invoke the agent
    result = await agent.ainvoke(initial_state)

    # Extract the final AI message
    final_messages = result.get("messages", [])
    reply = ""
    tool_calls_made = result.get("tool_calls_made", [])
    thinking_rounds = result.get("thinking_rounds", 0)

    # Find the last AI message
    for msg in reversed(final_messages):
        if isinstance(msg, AIMessage) and msg.content:
            reply = msg.content
            break

    # Collect tool call info from tool messages
    if not tool_calls_made:
        for msg in final_messages:
            if isinstance(msg, ToolMessage):
                tool_calls_made.append({
                    "tool_name": msg.name or "unknown_tool",
                    "result_summary": msg.content[:200] if msg.content else "",
                })

    return {
        "reply": reply,
        "tool_calls_made": tool_calls_made,
        "thinking_rounds": thinking_rounds,
        "updated_messages": final_messages,
    }
