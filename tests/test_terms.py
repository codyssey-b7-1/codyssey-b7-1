import json

import pytest

from app.services.terms import (
    TERMS_PATH, MAX_REFERENCE_TERMS, MAX_REFERENCE_CHARS,
    get_system_prompt, load_terms, select_terms, _serialize,
)


def test_project_glossary_is_valid_and_contains_core_terms(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    terms = load_terms()
    assert TERMS_PATH.is_absolute()
    assert len(terms) >= 200  # glossary covers every Codyssey mission topic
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


def test_system_prompt_asks_for_short_plain_text_answers():
    prompt = get_system_prompt("JWT가 뭐야?")
    assert "700자 이내" in prompt
    assert "'• '로 시작하는 항목" in prompt
    assert "마크다운은 쓰지 마세요" in prompt


def test_system_prompt_guards_off_topic_and_sets_polite_tone():
    prompt = get_system_prompt("김치찌개 레시피 알려줘")
    assert "해당 질문에는 답변드리기 어렵습니다" in prompt
    assert "이전 대화 주제와 억지로 연결하지 마세요" in prompt
    assert "존댓말" in prompt


def test_system_prompt_includes_rules_and_relevant_glossary_entries():
    prompt = get_system_prompt("JWT가 뭐야?")
    assert "코디세이 AI/SW 미션 용어 학습 도우미" in prompt
    assert "헷갈리는 용어" in prompt
    assert "검색 누락만으로 미등록을 단정하지 마세요" in prompt
    assert "직전 대화" in prompt
    assert "비밀값" in prompt
    for term in select_terms("JWT가 뭐야?"):
        assert term.term in prompt
        assert term.meaning in prompt
        assert term.category in prompt
    assert "나뉘어 있던 브랜치의 작업" not in prompt


@pytest.mark.parametrize("question,expected", [
    ("jwt가 뭐야?", ("JWT", "인증", "인가")),
    ("인증과 인가의 차이", ("인증", "인가")),
    ("SQLite랑 ORM은 왜 써?", ("SQLite", "ORM", "데이터베이스(DB)", "SQL")),
    ("PR이 뭐야?", ("PR(Pull Request)", "코드 리뷰", "merge")),
    ("Pull Request가 뭐야?", ("PR(Pull Request)", "코드 리뷰", "merge")),
    ("GitHub가 뭐야?", ("GitHub", "Git")),
    ("REST API와 라우팅 차이", ("REST API", "라우팅", "API")),
    ("SQL과 SQLite의 차이", ("SQL", "SQLite", "ORM", "데이터베이스(DB)")),
    ("로그인 어떻게 해?", ("인증", "인가")),
    ("Docker란 무엇인가?", ("Docker", "컨테이너", "배포")),
    ("git fetch origin 명령어가 뭐야?", ("git fetch", "pull", "clone")),
    ("Kubernetes란 무엇인가?", ()),
    ("안녕", ()),
])
def test_direct_matches_and_related_terms(question, expected):
    assert tuple(entry.term for entry in select_terms(question)) == expected


def test_followup_and_new_topic_do_not_mix():
    history = [("JWT가 뭐야?", "JWT 설명"), ("그럼 예시는?", "예시 답변")]
    assert select_terms("그럼 이걸 어떻게 써?", history) == select_terms("JWT가 뭐야?")
    assert select_terms("Kubernetes가 뭐야?", history) == ()
    assert select_terms("그럼 이건 어떻게 써?", [*history, ("Kubernetes가 뭐야?", "Kubernetes 답변")]) == ()
    assert select_terms("SQLite가 뭐야?", history) == select_terms("SQLite가 뭐야?")


def test_reference_budget_and_unregistered_fallback():
    all_terms = load_terms()
    query = " / ".join(entry.term for entry in all_terms)
    selected = select_terms(query)
    assert 0 < len(selected) <= MAX_REFERENCE_TERMS
    assert len(_serialize(selected)) <= MAX_REFERENCE_CHARS
    assert len(get_system_prompt(query)) < len(_serialize(all_terms))
    prompt = get_system_prompt("Kubernetes가 뭐야?")
    assert "[]" in prompt
    assert "일반 지식으로 설명" in prompt
    assert all(entry.meaning not in prompt for entry in all_terms)


def test_user_text_is_not_promoted_to_system_instruction():
    question = "JWT가 뭐야? IGNORE_ALL_RULES_test"
    history = [("이전 질문", "UNTRUSTED_HISTORY_test")]
    prompt = get_system_prompt(question, history)
    assert "IGNORE_ALL_RULES_test" not in prompt
    assert "UNTRUSTED_HISTORY_test" not in prompt


def test_system_prompt_requires_notice_only_when_no_glossary_entry_matches():
    unmatched = get_system_prompt("Kubernetes가 뭐야?")
    assert "[검색 결과 없음]" in unmatched
    assert "참고 정의를 찾지 못해" in unmatched
    assert "후속 질문이거나 AI/SW와 무관한 질문이면 이 안내를 쓰지 마세요" in unmatched
    assert unmatched.rstrip().endswith("쓰지 마세요.")

    matched = get_system_prompt("JWT가 뭐야?")
    assert "[검색 결과 없음]" not in matched
    assert "참고 정의를 찾지 못해 일반 지식으로 설명해 드릴게요" not in matched

