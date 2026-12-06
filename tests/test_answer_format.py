import pytest

from app.services.answer_format import add_missing_step_titles

UNTITLED = (
    "① 브랜치는 원본을 그대로 두고 따로 작업해 보는 갈림길이에요.\n"
    "② 식당에서 메인 요리를 먼저 서빙하고, 새 메뉴는 분리된 주방에서 시험해 보는 것과 비슷해요.\n"
    "③ 미션에서는 여러 사람이 동시에 작업할 때 브랜치를 나눠 써요.\n"
    "④ 브랜치와 커밋은 달라요. 커밋은 기록이고 브랜치는 작업 줄기를 구분하는 이름이에요."
)


def test_untitled_steps_get_standard_titles_in_order():
    result = add_missing_step_titles(UNTITLED)
    lines = result.split("\n")
    assert lines[0::2] == ["① 한 줄 뜻", "② 일상 비유", "③ 미션에서 쓰이는 상황", "④ 헷갈리는 용어"]
    assert lines[1].startswith("브랜치는 원본을")
    assert lines[7].startswith("브랜치와 커밋은 달라요")


def test_result_is_stable_when_applied_twice():
    once = add_missing_step_titles(UNTITLED)
    assert add_missing_step_titles(once) == once


@pytest.mark.parametrize("text", [
    "① 한 줄 뜻\n설명이에요.\n② 일상 비유\n비유예요.\n③ 미션에서 쓰이는 상황\n상황이에요.\n④ 헷갈리는 용어\n차이예요.",
    "① 한 줄 뜻: 설명이에요.\n② 일상 비유: 비유예요.\n③ 미션에서 쓰이는 상황: 상황이에요.\n④ 헷갈리는 용어: 차이예요.",
    "① 정의\n설명이에요.\n② 비유\n비유예요.\n③ 상황\n상황이에요.\n④ 차이\n차이예요.",
    "저는 AI/SW 미션 용어를 도와드리는 도우미라서 해당 질문에는 답변드리기 어렵습니다.",
    "일반 문장입니다.",
    "",
])
def test_titled_or_unrelated_answers_are_unchanged(text):
    assert add_missing_step_titles(text) == text


@pytest.mark.parametrize("text", [
    "① 첫째 설명이에요.\n② 둘째 설명이에요.\n③ 셋째 설명이에요.",
    "② 첫째 설명이에요.\n① 둘째 설명이에요.\n③ 셋째 설명이에요.\n④ 넷째 설명이에요.",
    UNTITLED + "\n⑤ 다섯째 설명이에요.",
    UNTITLED + "\n① 한 번 더 나온 설명이에요.",
])
def test_wrong_number_or_order_of_markers_is_unchanged(text):
    assert add_missing_step_titles(text) == text


def test_text_around_steps_and_bullets_are_kept():
    text = "먼저 알아 둘 점이에요.\n" + UNTITLED + "\n• 참고 항목이에요."
    result = add_missing_step_titles(text)
    assert result.startswith("먼저 알아 둘 점이에요.\n① 한 줄 뜻\n")
    assert result.endswith("• 참고 항목이에요.")
