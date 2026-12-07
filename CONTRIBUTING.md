# 협업 컨벤션

## 브랜치
`feature/*` → `develop` → `main`. `main`·`develop` 직접 push 금지.

| 종류 | 형식 | 예시 |
| --- | --- | --- |
| 기능 | `feature/<파트>-<내용>` | `feature/auth-signup` |
| 수정 | `fix/<파트>-<내용>` | `fix/chat-timeout` |
| 문서 | `docs/<내용>` | `docs/erd` |

파트: `auth`, `ai`, `data`, `web`, `infra`

## 커밋
`<타입>: <무엇을 했는지>` — 예: `feat: 회원가입 API 추가`

| 타입 | 용도 |
| --- | --- |
| feat | 기능 추가 |
| fix | 버그 수정 |
| docs | 문서 |
| style | 화면 스타일, 포맷 |
| refactor | 동작 변화 없는 구조 개선 |
| test | 테스트 |
| chore | 설정, 의존성 |

- 작업 단위가 끝날 때마다 커밋합니다. 1인당 의미 있는 커밋 10회 이상이 필수입니다.
- 첫 커밋 전에 `git config user.email`이 GitHub 계정에 등록된 이메일인지 확인합니다.

## Pull Request
- 대상 브랜치는 `develop`, 승인 1명 후 **Merge commit**으로 병합합니다 (Squash 금지).
- 본문에 변경 내용·이유·테스트 방법을 적습니다.
- 리뷰는 하루 안에 합니다.

## 작업 순서
```bash
git switch develop && git pull
git switch -c feature/auth-signup
# 작업
pytest
git add <파일> && git commit -m "feat: 회원가입 API 추가"
git push -u origin feature/auth-signup
```

## 코드 규칙
- Python: `snake_case`, 타입 힌트 사용. JavaScript: `camelCase`.
- 환경 변수는 `app/core/config.py`에서만 읽고, 추가하면 `.env.example`도 고칩니다.
- API 오류는 `AppError`를 사용합니다. 형식: `{"error": "코드", "message": "안내문"}`
- 로그는 `event_name key=value` 형태. 비밀번호·토큰·API 키는 기록하지 않습니다.
- API 요청/응답(`app/schemas`)을 바꾸면 팀에 먼저 알리고 `docs/API.md`를 고칩니다.

## 담당 영역
| 담당 | 주요 파일 |
| --- | --- |
| 김문정(`segretoo`) 팀장 | `app/main.py`, `app/core/`, 배포, README |
| 장양환(`surilog`) 인증 | `app/api/auth.py`, `app/api/deps.py`, `app/schemas/auth.py` |
| 김민아(`mina1016`) AI 연동 | `app/services/ai.py`, `app/schemas/chat.py` |
| 신지섭(`tlswltjq`) 데이터 | `app/db/`, `app/api/chat.py`, `scripts/` |
| 김남섭(`rye6837-web`) 화면 | `app/static/` |

다른 담당의 파일을 고칠 때는 미리 알립니다.

## 비밀값
`.env`는 커밋하지 않습니다. API 키는 디스코드에도 올리지 않습니다.

## 막혔을 때
30분 이상 막히면 `#질문`에 에러 전문과 시도한 것을 올립니다.
