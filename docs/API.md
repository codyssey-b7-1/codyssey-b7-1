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

| 상태 | 코드 | 상황 |
| --- | --- | --- |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료 |
| 404 | `NOT_FOUND` | 없는 세션 또는 남의 세션 |
| 422 | `INVALID_INPUT` | 빈 질문, 2000자 초과 등 |
| 502 | `AI_ERROR` | AI API 실패 |
| 504 | `AI_TIMEOUT` | AI API 시간 초과 |
