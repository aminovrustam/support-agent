from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent.graph import SupportAgent
from app.api.dependencies import get_llm_provider_dependency
from app.db.database import get_db
from app.db.repositories import get_user
from app.db.schemas import ChatRequest, ChatResponse
from app.llm.provider import LLMProvider

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    llm_provider: LLMProvider = Depends(get_llm_provider_dependency),
) -> ChatResponse:
    if get_user(db, request.user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")
    agent = SupportAgent(llm_provider=llm_provider, db=db)
    try:
        return agent.run(user_id=request.user_id, message=request.message)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
