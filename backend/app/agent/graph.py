"""The agent's reasoning loop: LangGraph's prebuilt ReAct agent.

This gives us the standard "understand intent -> pick a tool -> observe the
result -> decide if more tools are needed -> answer" loop without hand-rolling
a state graph: the model is handed the tool schemas, calls whichever it needs
(zero or more times, in any order), and produces a final natural-language
answer once it has enough information.
"""

from typing import Any, AsyncIterator

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools import build_tools
from app.config import settings

MAX_HISTORY_MESSAGES = 20

# Friendly progress-indicator labels shown while each tool is running.
TOOL_LABELS: dict[str, str] = {
    "list_my_repositories": "Listing your repositories",
    "get_repository_structure": "Reading folder structure",
    "read_file_content": "Reading file content",
    "get_repository_overview": "Gathering repository overview",
    "get_recent_commits": "Reading recent commits",
    "git_log": "$ git log",
    "git_blame": "$ git blame",
    "git_diff_between_refs": "$ git diff",
    "get_pull_request_details": "$ gh pr view",
}


class AgentServiceError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def _history_to_messages(history: list[dict[str, str]]) -> list[BaseMessage]:
    messages: list[BaseMessage] = []
    for turn in history[-MAX_HISTORY_MESSAGES:]:
        role = turn.get("role")
        content = (turn.get("content") or "").strip()
        if not content:
            continue
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


async def run_agent(message: str, history: list[dict[str, str]], token: str, login: str) -> str:
    """Run one turn of the chatbot: build a fresh agent bound to this user's
    token, feed it the conversation so far plus the new message, and return
    its final text reply.
    """
    if not settings.openai_api_key:
        raise AgentServiceError(500, "OPENAI_API_KEY is not configured on the server.")
    if not message.strip():
        raise AgentServiceError(400, "Message must not be empty.")

    model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.2)
    tools = build_tools(token, login)
    agent = create_react_agent(model, tools, prompt=SYSTEM_PROMPT.format(login=login))

    messages = _history_to_messages(history)
    messages.append(HumanMessage(content=message))

    try:
        result: dict[str, Any] = await agent.ainvoke({"messages": messages})
    except Exception as exc:  # noqa: BLE001 - any agent-loop failure should surface as a clean error
        raise AgentServiceError(502, f"The AI agent failed to respond: {exc}") from exc

    for msg in reversed(result.get("messages", [])):
        if isinstance(msg, AIMessage) and isinstance(msg.content, str) and msg.content.strip():
            return msg.content

    raise AgentServiceError(502, "The AI agent did not return a response.")


async def stream_agent(
    message: str, history: list[dict[str, str]], token: str, login: str
) -> AsyncIterator[dict[str, Any]]:
    """Run one turn of the chatbot, yielding step-by-step progress events as
    the agent works: which tool it's calling, the final answer's tokens as
    they're generated, and a closing "done" (or "error") event.

    Event shapes:
      {"type": "tool_start", "tool": "...", "label": "..."}
      {"type": "tool_end", "tool": "..."}
      {"type": "token", "content": "..."}
      {"type": "done"}
      {"type": "error", "message": "..."}
    """
    if not settings.openai_api_key:
        yield {"type": "error", "message": "OPENAI_API_KEY is not configured on the server."}
        return
    if not message.strip():
        yield {"type": "error", "message": "Message must not be empty."}
        return

    model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.2)
    tools = build_tools(token, login)
    agent = create_react_agent(model, tools, prompt=SYSTEM_PROMPT.format(login=login))

    messages = _history_to_messages(history)
    messages.append(HumanMessage(content=message))

    try:
        async for event in agent.astream_events({"messages": messages}, version="v2"):
            kind = event["event"]
            if kind == "on_tool_start":
                name = event.get("name", "")
                yield {"type": "tool_start", "tool": name, "label": TOOL_LABELS.get(name, f"Running {name}")}
            elif kind == "on_tool_end":
                yield {"type": "tool_end", "tool": event.get("name", "")}
            elif kind == "on_chat_model_stream":
                chunk = event["data"].get("chunk")
                content = getattr(chunk, "content", "") if chunk is not None else ""
                if content:
                    yield {"type": "token", "content": content}
    except Exception as exc:  # noqa: BLE001 - any agent-loop failure should surface as a clean error
        yield {"type": "error", "message": f"The AI agent failed to respond: {exc}"}
        return

    yield {"type": "done"}
