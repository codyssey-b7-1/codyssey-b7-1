async def generate_answer(question: str, history: list[tuple[str, str]]) -> str:
    """AI 응답 생성 (B 담당).

    TODO(B): httpx로 AI API 호출. history(최근 Q/A)를 문맥으로 넣고,
    타임아웃은 AppError(504, "AI_TIMEOUT", ...), 그 외 실패는 AppError(502, "AI_ERROR", ...).
    """
    return f"[임시 응답] 받은 질문: {question}"
