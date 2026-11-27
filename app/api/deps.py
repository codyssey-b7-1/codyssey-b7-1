from dataclasses import dataclass


@dataclass
class CurrentUser:
    id: int
    email: str


def get_current_user() -> CurrentUser:
    """임시 로그인 사용자.

    TODO(A): Authorization 헤더의 JWT를 검증하고, 실패하면 401을 반환하도록 교체한다.
    교체 전에는 누구나 챗봇 API를 쓸 수 있으므로 AI API 키를 배포 서버에 넣지 않는다.
    """
    return CurrentUser(id=1, email="dev@example.com")
