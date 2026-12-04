"""Opt-in smoke test using the locally configured provider; may consume API quota.

Run from the project root: python -m scripts.check_ai_live
Never prints the API key, settings object, raw provider errors, or tokens.
"""

import asyncio

from app.core.errors import AppError
from app.services.ai import generate_answer


async def main() -> int:
    cases = [
        ("등록 용어", "JWT가 뭐야?", True),
        ("후속 질문", "그럼 이걸 우리 프로젝트에서는 어떻게 써?", False),
        ("용어 비교", "인증과 인가의 차이는?", True),
        ("미등록 용어", "Docker가 뭐야?", True),
    ]
    history: list[tuple[str, str]] = []
    for label, question, reset_history in cases:
        if reset_history:
            history = []
        print(f"\n[{label}] {question}", flush=True)
        try:
            answer = await generate_answer(question, history)
        except AppError as exc:
            print(f"FAIL: {exc.status_code} {exc.code}", flush=True)
            return 1
        print(answer, flush=True)
        history.append((question, answer))
    print("\nPASS: 4 real provider responses received. Review factual accuracy and context manually.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
