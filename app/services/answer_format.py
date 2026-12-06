"""Add the missing step titles when the model numbers its answer without naming the steps."""

STEP_LABELS = ("한 줄 뜻", "일상 비유", "미션에서 쓰이는 상황", "헷갈리는 용어")
STEP_MARKERS = "①②③④"
_ANY_MARKER = "①②③④⑤⑥⑦⑧⑨"
_SENTENCE_END = (".", "。", "!", "?", "요", "다")
_TITLE_MAX_LENGTH = 30


def _is_untitled(rest: str) -> bool:
    """True when text after the marker is a sentence, not a title such as '① 한 줄 뜻'."""
    if not rest or rest.startswith(STEP_LABELS):
        return False
    return len(rest) > _TITLE_MAX_LENGTH or rest.endswith(_SENTENCE_END)


def add_missing_step_titles(answer: str) -> str:
    """Insert the four standard titles only for exactly ①~④ in order, all without titles.

    Any other shape (missing/extra/out-of-order markers, existing titles, refusals) is
    returned unchanged so a wrong title is never attached to unrelated text.
    """
    lines = answer.splitlines()
    positions = [index for index, line in enumerate(lines) if line.lstrip()[:1] in tuple(_ANY_MARKER)]
    if [lines[index].lstrip()[0] for index in positions] != list(STEP_MARKERS):
        return answer
    rests = [lines[index].lstrip()[1:].strip() for index in positions]
    if not all(_is_untitled(rest) for rest in rests):
        return answer

    result: list[str] = []
    for index, line in enumerate(lines):
        if index in positions:
            step = positions.index(index)
            result.extend([f"{STEP_MARKERS[step]} {STEP_LABELS[step]}", rests[step]])
        else:
            result.append(line)
    return "\n".join(result)
