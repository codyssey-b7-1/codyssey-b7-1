# API 명세 (초안)

오류 응답 형식: `{"error": "코드", "message": "안내문"}`
인증이 필요한 API는 `Authorization: Bearer <access_token>` 헤더를 사용합니다.

| 메서드 | 경로 | 인증 | 요청 본문 | 성공 응답 |
| --- | --- | --- | --- | --- |
| GET | `/health` | X | - | 200 `{"status":"ok"}` |
| POST | `/auth/signup` | X | `{"email","password"}` | 201 `{"id","email"}` |
| POST | `/auth/login` | X | `{"email","password"}` | 200 `{"access_token","token_type"}` |
| POST | `/chat/sessions` | O | - | 201 `{"id","title","created_at"}` |
| GET | `/chat/sessions` | O | - | 200 세션 배열 |
| POST | `/chat/sessions/{id}/messages` | O | `{"question"}` | 201 `{"id","session_id","question","answer","created_at"}` |
| GET | `/chat/sessions/{id}/messages` | O | - | 200 메시지 배열 |

회원가입·로그인 입력 규칙
- 이메일: 5~255자. 앞뒤 공백 제거 후 소문자로 저장·비교 (`Alice@X.com` = `alice@x.com`)
- 비밀번호(회원가입): 8~64자, 그리고 72바이트 이하 (한글은 글자당 3바이트라 24자를 넘으면 거절될 수 있음)
- 토큰 유효 시간: `JWT_EXPIRE_MINUTES` (기본 60분)

| 상태 | 코드 | 상황 |
| --- | --- | --- |
| 401 | `INVALID_CREDENTIALS` | 로그인 실패 (이메일 없음·비밀번호 틀림을 구분하지 않음) |
| 409 | `DUPLICATE_EMAIL` | 이미 가입된 이메일로 회원가입 |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료 |
| 404 | `NOT_FOUND` | 없는 세션 또는 남의 세션 |
| 422 | `INVALID_INPUT` | 빈 질문, 2000자 초과 등 |
| 502 | `AI_ERROR` | AI API 실패 |
| 504 | `AI_TIMEOUT` | AI API 시간 초과 |
