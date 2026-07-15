import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.agent.graph import AgentServiceError, run_agent, stream_agent
from app.models.schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


def _require_session(request: Request) -> tuple[dict, str]:
    user = request.session.get("user")
    access_token = request.session.get("access_token")
    if not user or not access_token:
        raise HTTPException(status_code=401, detail="Not logged in.")
    return user, access_token


@router.post("/chat")
async def chat(request: Request, payload: ChatRequest) -> ChatResponse:
    """Non-streaming chat: returns the assistant's full reply in one response."""
    user, access_token = _require_session(request)
    history = [{"role": m.role, "content": m.content} for m in payload.history]

    try:
        reply = await run_agent(payload.message, history, access_token, user["login"])
    except AgentServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return ChatResponse(reply=reply)


@router.post("/chat/stream")
async def chat_stream(request: Request, payload: ChatRequest) -> StreamingResponse:
    """Streaming chat: emits Server-Sent Events as the agent works.

    Event stream (each line is `data: <json>\\n\\n`):
      {"type": "tool_start", "tool": "...", "label": "..."}  - a tool call began
      {"type": "tool_end", "tool": "..."}                    - that tool call finished
      {"type": "token", "content": "..."}                    - a chunk of the final answer
      {"type": "done"}                                       - the reply is complete
      {"type": "error", "message": "..."}                    - something failed
    """
    user, access_token = _require_session(request)
    history = [{"role": m.role, "content": m.content} for m in payload.history]

    async def event_source():
        async for event in stream_agent(payload.message, history, access_token, user["login"]):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
