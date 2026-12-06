"""Opt-in smoke test: real provider calls may consume quota.

Run from the project root. The single unregistered case makes just one request.
Never prints credentials, raw provider error bodies, or access tokens.
"""

import argparse
import asyncio
import math

from app.core.errors import AppError
from app.core.logging import setup_logging
from app.services.ai import generate_answer

CASES = (
    ("registered", "등록 용어", "JWT가 뭐야?", True),
    ("followup", "후속 질문", "그럼 이걸 우리 프로젝트에서는 어떻게 써?", False),
    ("comparison", "용어 비교", "인증과 인가의 차이는?", True),
    ("unregistered", "미등록 용어", "Kubernetes가 뭐야?", True),
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=["all", *(case[0] for case in CASES)], default="all",
                        help="followup includes a registered seed question")
    parser.add_argument("--delay", type=float, default=0,
                        help="seconds between calls (optional; no automatic retry)")
    args = parser.parse_args(argv)
    if not math.isfinite(args.delay) or args.delay < 0:
        parser.error("--delay must be a finite non-negative number")
    return args


async def main(case: str = "all", delay: float = 0) -> int:
    cases = [entry for entry in CASES if case == "all" or entry[0] == case
             or (case == "followup" and entry[0] == "registered")]
    if not cases:
        raise ValueError("unknown smoke case")
    history: list[tuple[str, str]] = []
    for index, (_, label, question, reset_history) in enumerate(cases):
        if index and delay:
            await asyncio.sleep(delay)
        if reset_history:
            history = []
        print(f"\n[{label}] {question}", flush=True)
        try:
            answer = await generate_answer(question, history)
        except AppError as exc:
            print(f"FAIL: {exc.status_code} {exc.code}. Check the failure log and provider quota; no retry was sent.", flush=True)
            return 1
        print(answer, flush=True)
        history.append((question, answer))
    print(f"\nPASS: {len(cases)} real provider response(s) received. Review accuracy and format manually.")
    if case in ("all", "unregistered"):
        print("Kubernetes QA: check no matching glossary definition is acknowledged, pod/cluster are explained correctly, and confusing terms are distinguished.")
    return 0


if __name__ == "__main__":
    args = parse_args()
    setup_logging()
    raise SystemExit(asyncio.run(main(args.case, args.delay)))
