# API 명세

오류 응답 형식: `{"error": "코드", "message": "안내문"}`
인증이 필요한 API는 `Authorization: Bearer <access_token>` 헤더를 사용합니다.

| 메서드 | 경로 | 인증 | 요청 본문 | 성공 응답 |
| --- | --- | --- | --- | --- |
| GET | `/health` | X | - | 200 `{"status":"ok"}` |
| POST | `/auth/signup` | X | `{"email","password"}` | 201 `{"id","email"}` |
| POST | `/auth/login` | X | `{"email","password"}` | 200 `{"access_token","token_type"}` |
| POST | `/chat/sessions` | O | - | 201 `{"id","title","created_at"}` |
| GET | `/chat/sessions` | O | - | 200 내 세션 배열 (최근 생성 순) |
| POST | `/chat/sessions/{id}/messages` | O | `{"question"}` | 201 `{"id","session_id","question","answer","created_at"}` |
| GET | `/chat/sessions/{id}/messages` | O | - | 200 메시지 배열 (오래된 순) |
| DELETE | `/chat/sessions/{id}` | O | - | 204 (본문 없음) |

채팅 규칙
- 모든 시간은 UTC로 응답한다 (예: `2026-12-04T09:00:00Z`).
- 질문과 답변은 AI 답변을 받은 뒤 한 번에 저장한다. AI 호출이 실패하면 아무것도 저장하지 않는다.
- 대화 제목: 새 세션은 `"새 대화"`. 첫 질문을 보내면 질문 앞 24자(넘으면 끝에 `…`)로 바뀌어 저장된다.
- 대화 삭제: 목록과 조회 API에서 숨기는 방식이다. 질문·답변은 DB(`messages`)에 로그로 남고 `chat_sessions.deleted_at`에 삭제 시각이 기록된다. 삭제한 대화에 질문하거나 다시 삭제하면 404.
- AI에는 같은 세션의 최근 대화 `AI_CONTEXT_TURNS`개(기본 5)를 오래된 순으로 함께 보낸다.

회원가입·로그인 입력 규칙
- 이메일: 5~255자. 앞뒤 공백 제거 후 소문자로 저장·비교 (`Alice@X.com` = `alice@x.com`)
- 비밀번호(회원가입): 8~64자. 영문·숫자·특수문자(ASCII)만 허용하고 영문과 숫자를 각각 1개 이상 포함 (한글·공백 불가)
- 토큰 유효 시간: `JWT_EXPIRE_MINUTES` (기본 60분)
- 로그인 시도 제한: 같은 이메일로 5분 안에 5번 틀리면 5분간 잠김 (맞는 비밀번호도 429). 성공하면 횟수 초기화. 없는 이메일도 똑같이 잠김

| 상태 | 코드 | 상황 |
| --- | --- | --- |
| 401 | `INVALID_CREDENTIALS` | 로그인 실패 (이메일 없음·비밀번호 틀림을 구분하지 않음) |
| 409 | `DUPLICATE_EMAIL` | 이미 가입된 이메일로 회원가입 |
| 429 | `TOO_MANY_ATTEMPTS` | 로그인 실패가 너무 많아 잠시 잠김 |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료, 또는 토큰의 사용자가 DB에 없음 |
| 404 | `NOT_FOUND` | 없는 세션 또는 남의 세션 |
| 422 | `INVALID_INPUT` | 빈 질문, 500자 초과, 가입 비밀번호 규칙 위반 등 |
| 502 | `AI_ERROR` | AI API 실패 |
| 504 | `AI_TIMEOUT` | AI API 시간 초과 |
| 500 | `DB_ERROR` | 세션·메시지 저장 실패 (저장 내용은 되돌림) |
