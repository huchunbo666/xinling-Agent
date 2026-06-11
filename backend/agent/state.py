"""XinLing Agent state schema extending LangGraph AgentState."""
from typing import Annotated, List, Optional
from langchain.agents import AgentState
from langgraph.graph.message import add_messages


class XinLingState(AgentState):
    """Extended state for the psychological counseling agent.

    Inherits from AgentState which provides:
        - messages: Annotated[list[AnyMessage], add_messages]
        - jump_to: Optional[str]
        - structured_response: Optional[dict]
    """

    # Session tracking
    session_id: str = ""
    user_nickname: str = "朋友"
    response_style: str = "warm"  # warm | professional | brief

    # ReAct cycle tracking
    tool_calls_made: List[dict] = []
    thinking_rounds: int = 0

    # Control flags
    needs_tool: bool = False
    disclaimer_shown: bool = False

    # Output
    final_answer: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True
