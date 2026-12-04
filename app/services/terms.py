"""Load the project-owned glossary without depending on the working directory."""

import json
from dataclasses import dataclass
from pathlib import Path

TERMS_PATH = Path(__file__).resolve().parents[1] / "data" / "terms.json"


@dataclass(frozen=True)
class Term:
    term: str
    meaning: str
    category: str


def load_terms(path: Path = TERMS_PATH) -> tuple[Term, ...]:
    """Validate the JSON structure and reject empty or duplicate terms."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("glossary must be a non-empty list")
    result: list[Term] = []
    seen: set[str] = set()
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("invalid glossary entry")
        fields = [item.get(key) for key in ("term", "meaning", "category")]
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("invalid glossary fields")
        term, meaning, category = (value.strip() for value in fields)
        key = term.casefold()
        if key in seen:
            raise ValueError("duplicate glossary term")
        seen.add(key)
        result.append(Term(term, meaning, category))
    return tuple(result)
