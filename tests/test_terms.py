import json

import pytest

from app.services.terms import TERMS_PATH, load_terms


def test_project_glossary_is_valid_and_contains_core_terms(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    terms = load_terms()
    assert TERMS_PATH.is_absolute()
    assert len(terms) >= 41  # the initial project dataset may grow
    by_name = {term.term: term for term in terms}
    assert {"JWT", "Git", "PR(Pull Request)", "SQLite", "ORM"} <= by_name.keys()
    assert "서명" in by_name["JWT"].meaning
    assert len({term.term.casefold() for term in terms}) == len(terms)


@pytest.mark.parametrize("data", [
    {}, [], ["bad"], [{"term": "JWT", "meaning": "", "category": "보안"}],
    [{"term": "JWT", "meaning": "설명", "category": 1}],
    [{"term": "JWT", "meaning": "설명"}],
    [{"term": "JWT", "meaning": "설명", "category": "보안"},
     {"term": " jwt ", "meaning": "다른 설명", "category": "보안"}],
])
def test_invalid_glossary_rejected(tmp_path, data):
    path = tmp_path / "terms.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        load_terms(path)


def test_invalid_json_and_missing_file_rejected(tmp_path):
    path = tmp_path / "terms.json"
    with pytest.raises(FileNotFoundError):
        load_terms(path)
    path.write_text("not JSON", encoding="utf-8")
    with pytest.raises(ValueError):
        load_terms(path)
