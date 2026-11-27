from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, get_current_user
from app.core.logging import logger
from app.schemas.chat import MessageRequest, MessageResponse, SessionResponse
from app.services.ai import generate_answer

router = APIRouter(prefix="/chat/sessions", tags=["chat"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


# TODO(C): 아래 임시 응답을 DB 저장·조회로 교체한다. 본인 세션이 아니면 404.


@router.post("", response_model=SessionResponse, status_code=201)
def create_session(user: CurrentUser = Depends(get_current_user)):
    return SessionResponse(id=1, title="새 대화", created_at=_now())


@router.get("", response_model=list[SessionResponse])
def list_sessions(user: CurrentUser = Depends(get_current_user)):
    return [SessionResponse(id=1, title="새 대화", created_at=_now())]


@router.post("/{session_id}/messages", response_model=MessageResponse, status_code=201)
async def send_message(
    session_id: int,
    body: MessageRequest,
    user: CurrentUser = Depends(get_current_user),
):
    logger.info("ai_call_start user_id=%s session_id=%s", user.id, session_id)
    answer = await generate_answer(body.question, history=[])
    logger.info("ai_call_success user_id=%s session_id=%s", user.id, session_id)
    return MessageResponse(
        id=1, session_id=session_id, question=body.question, answer=answer, created_at=_now()
    )


@router.get("/{session_id}/messages", response_model=list[MessageResponse])
def list_messages(session_id: int, user: CurrentUser = Depends(get_current_user)):
    return []
