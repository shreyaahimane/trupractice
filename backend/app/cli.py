"""Terminal-based client for the Pinky GitHub agent.

Run from the backend/ directory, with the venv active:

    python -m app.cli

Every request goes through two gates before anything runs:

1. An analysis-type menu, asked up front for every query:

    You: fetch my repository
    Pinky:
    "Please select what you want to analyze:
    1. Whole repository analysis
    2. Specific file analysis
    3. Other (custom request)"
    Select an option (1/2/3): 1

2. A per-tool Yes/No approval, right before the agent touches the GitHub
   API in any way - listing repos, fetching a repo's structure, reading a
   file, pulling an overview, or reading commits - mirroring Claude Code's
   tool-approval prompts:

    Pinky:
    "I need permission to fetch the list of your GitHub repositories.
    Proceed? (Yes/No)"
    You: Yes
    Pinky: Here are your repositories: ...

Only a reply of exactly "Yes" runs the action; anything else (including
"No") cancels it and nothing is executed.

This gate #2 is real LangGraph human-in-the-loop, not a bare input() call:
each tool calls `interrupt()` (see agent/tools.py), which pauses the whole
graph and checkpoints its state via an InMemorySaver. This script inspects
`agent.get_state(config)` to notice the pause, asks the question, and
resumes the *same* paused graph with `Command(resume=<bool>)` - the tool
call picks up exactly where `interrupt()` left off.
"""

import asyncio
from typing import Any

import httpx
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools import build_tools
from app.config import settings

GITHUB_USER_URL = "https://api.github.com/user"
THREAD_ID = "pinky-cli-session"

MENU_TEXT = (
    "Please select what you want to analyze:\n"
    "1. Whole repository analysis\n"
    "2. Specific file analysis\n"
    "3. Other (custom request)"
)


async def _login(token: str) -> str:
    """Verify the token against GitHub's API and return the username."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            GITHUB_USER_URL,
            headers={"Authorization": f"token {token}", "Accept": "application/vnd.github+json"},
        )
    if response.status_code == 401:
        raise SystemExit("That GitHub token is invalid or has expired.")
    if response.status_code >= 400:
        raise SystemExit(f"Failed to verify the GitHub token (status {response.status_code}).")
    return response.json()["login"]


def _permission_message(tool_name: str, args: dict[str, Any]) -> str:
    """Phrase the pending action as a plain-language permission request."""
    repo = args.get("repo_full_name")
    file_path = args.get("file_path")
    if tool_name == "list_my_repositories":
        return "I need permission to fetch the list of your GitHub repositories."
    if tool_name == "get_repository_structure":
        return f"I need permission to fetch and analyze the folder structure of '{repo}'."
    if tool_name == "read_file_content":
        return f"I need permission to read the file '{file_path}' in '{repo}'."
    if tool_name == "get_repository_overview":
        return f"I need permission to fetch and analyze your GitHub repository '{repo}'."
    if tool_name == "get_recent_commits":
        return f"I need permission to fetch your recent commits in '{repo}'."
    return f"I need permission to run '{tool_name}'."


def _select_analysis_option() -> str:
    """Ask the user to classify their request before the agent does anything.

    Runs before every GitHub-related query, ahead of the per-tool Yes/No
    approval gate below. Returns "1", "2", or "3".
    """
    print(f'\nPinky:\n"{MENU_TEXT}"')
    while True:
        choice = input("Select an option (1/2/3): ").strip()
        if choice in ("1", "2", "3"):
            return choice
        print("Please type 1, 2, or 3.")


def _build_augmented_message(original: str, choice: str) -> str:
    """Fold the user's menu choice into the message sent to the agent."""
    if choice == "1":
        return (
            f"{original}\n\n"
            "(The user selected: Whole repository analysis. Give a full overview - "
            "tech stack, folder structure, and a summary.)"
        )
    if choice == "2":
        target = input(
            "Which repository and file would you like analyzed? "
            "(e.g. 'octocat/Hello-World src/auth.py'): "
        ).strip()
        detail = f" Focus specifically on: {target}." if target else ""
        return f"{original}\n\n(The user selected: Specific file analysis.{detail})"
    # choice == "3": a custom request - the original message already says what they want.
    return original


def _ask_permission(tool_name: str, args: dict[str, Any]) -> bool:
    """Ask the user for explicit Yes/No approval for a paused tool call.

    Nothing resumes until the user replies "Yes" - any other reply
    (including "No" or a blank line) denies it, and the tool returns
    without ever touching the GitHub API.
    """
    message = _permission_message(tool_name, args)
    print(f'\nPinky:\n"{message}\nProceed? (Yes/No)"')
    answer = input("You: ").strip().lower()
    if answer == "yes":
        return True
    print("\nPinky: Understood - operation cancelled. I won't run that.")
    return False


def _pending_interrupt(agent: Any, config: dict[str, Any]) -> dict[str, Any] | None:
    """Return the {"tool", "args"} payload of a paused tool call, if any."""
    state = agent.get_state(config)
    for task in state.tasks:
        for intr in task.interrupts or ():
            return intr.value
    return None


async def _stream_reply(agent: Any, config: dict[str, Any], inputs: Any) -> None:
    """Run the graph until it next pauses (on an interrupt) or finishes,
    printing the assistant's tokens live as they arrive. `inputs` is either
    a fresh {"messages": [...]} turn or a Command(resume=...) to continue
    a paused one.
    """
    printed_prefix = False
    async for event in agent.astream_events(inputs, config, version="v2"):
        if event["event"] == "on_chat_model_stream":
            chunk = event["data"].get("chunk")
            content = getattr(chunk, "content", "") if chunk is not None else ""
            if content:
                if not printed_prefix:
                    print("\nPinky: ", end="", flush=True)
                    printed_prefix = True
                print(content, end="", flush=True)
    if printed_prefix:
        print()


async def _run_turn(agent: Any, config: dict[str, Any], message: str) -> None:
    """Run one user turn to completion. The checkpointer remembers prior
    turns for this thread_id, so only the new message is sent. Every time
    a tool pauses on interrupt(), ask for approval and resume with the
    decision - repeating until the turn finishes with no more pauses.
    """
    await _stream_reply(agent, config, {"messages": [HumanMessage(content=message)]})

    while True:
        payload = _pending_interrupt(agent, config)
        if payload is None:
            break
        approved = _ask_permission(payload.get("tool", ""), payload.get("args", {}))
        await _stream_reply(agent, config, Command(resume=approved))


async def main() -> None:
    if not settings.openai_api_key:
        raise SystemExit("OPENAI_API_KEY is not configured. Set it in backend/.env.")

    print("=== Pinky CLI ===")
    token = input("GitHub personal access token: ").strip()
    if not token:
        raise SystemExit("A GitHub token is required.")

    print("Verifying token...")
    login = await _login(token)
    print(f"Logged in as {login}.\n")

    model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.2)
    tools = build_tools(token, login, human_in_the_loop=True)
    checkpointer = InMemorySaver()
    agent = create_react_agent(
        model, tools, prompt=SYSTEM_PROMPT.format(login=login), checkpointer=checkpointer
    )
    config = {"configurable": {"thread_id": THREAD_ID}}

    print("Type a command, e.g. 'fetch my repos' or 'analyze auth.py in owner/repo'.")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not message:
            continue
        if message.lower() in ("exit", "quit"):
            break
        choice = _select_analysis_option()
        message = _build_augmented_message(message, choice)
        try:
            await _run_turn(agent, config, message)
        except Exception as exc:  # noqa: BLE001 - keep the REPL alive on a bad turn
            print(f"\n[error] {exc}")


if __name__ == "__main__":
    asyncio.run(main())
