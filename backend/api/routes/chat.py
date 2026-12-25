"""LangGraph Q&A chat endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from api.dependencies import container
from api.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    container.sessions.touch(req.session_id)
    config = {"configurable": {"thread_id": req.session_id}}

    payload = {
        "user_query": req.message,
        "session_id": req.session_id,
    }
    if req.user_profile:
        payload["user_profile"] = req.user_profile

    result = container.workflow.invoke(payload, config=config)
    return ChatResponse(
        session_id=req.session_id,
        intent=result.get("intent", "rule_qa"),
        answer=result.get("final_answer", ""),
        citations=result.get("citations") or [],
        provider_used=result.get("provider_used", "extractive_fallback"),
        model_used=result.get("model_used", "none"),
        degraded_mode=bool(result.get("degraded_mode", False)),
        cache_hit=bool(result.get("cache_hit", False)),
        user_profile=result.get("user_profile") or {},
    )
