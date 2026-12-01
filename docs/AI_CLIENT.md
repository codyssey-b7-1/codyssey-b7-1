# AI Client 연동 가이드

## 목적과 인터페이스

`app/services/ai.py`의 `async generate_answer(question, history) -> str`을 유지합니다.
HTTPX로 OpenAI 호환 Chat Completions API에 서버에서 요청합니다. 모델 공급자마다 별도 SDK를 설치할 필요가 없습니다.

## 모델 교체

프로젝트 루트의 로컬 `.env`에서 다음 세 값을 해당 공급자에 맞게 바꾼 뒤 서버를 재시작합니다.

```dotenv
AI_API_KEY=YOUR_PROVIDER_KEY
AI_BASE_URL=https://api.groq.com/openai/v1
AI_MODEL=openai/gpt-oss-120b
AI_TIMEOUT_SECONDS=30
AI_CONTEXT_TURNS=5
```

| 공급자 | AI_BASE_URL | AI_MODEL |
| --- | --- | --- |
| Groq | `https://api.groq.com/openai/v1` | 공급자 콘솔의 모델 ID (예: `openai/gpt-oss-120b`) |
| Google Gemini (OpenAI 호환 경로) | `https://generativelanguage.googleapis.com/v1beta/openai/` | 현재 계정에서 지원하는 Gemini 모델 ID |
| OpenRouter | `https://openrouter.ai/api/v1` | OpenRouter 모델 ID (무료 모델은 `:free` 여부 확인) |
| OpenAI | `https://api.openai.com/v1` | 계정에서 지원하는 채팅 모델 ID |

각 공급자의 키와 모델을 일치시켜야 합니다. 모델 가용성·무료 한도는 공급자 콘솔에서 확인합니다.
기본 URL 뒤에 `/chat/completions`가 자동으로 추가됩니다. HTTPS만 지원합니다. 한 번에 한 공급자/모델을 설정하며 자동 폴백, 동시 호출, 브라우저 모델 선택은 구현하지 않았습니다.
설정 누락 시 임시 응답 대신 `502 AI_ERROR`를 반환합니다.

공식 문서: [Groq](https://console.groq.com/docs/openai), [Gemini](https://ai.google.dev/gemini-api/docs/openai), [OpenRouter](https://openrouter.ai/docs), [OpenAI](https://platform.openai.com/docs/api-reference/chat).

## 문맥, 오류, 운영

- `history`는 같은 사용자·세션의 이전 Q/A 쌍을 오래된 순서부터 전달해야 합니다. 최근 `AI_CONTEXT_TURNS`개만 포함하며 0이면 이전 문맥을 사용하지 않습니다. 현재 채팅 라우터는 빈 목록을 전달하므로 실제 DB 연동은 데이터 담당 작업 후 통합해야 합니다.
- 전체 AI 호출 제한 시간과 HTTP I/O 제한을 `AI_TIMEOUT_SECONDS`에 맞춥니다. 타임아웃은 `504 AI_TIMEOUT`, HTTP 오류/네트워크 오류/잘못된 응답은 `502 AI_ERROR`입니다.
- 공급자 호출 시작·성공·실패, 지연 시간, 실패 종류/HTTP 상태를 기록합니다. 질문·응답 원문, 키, 인증 헤더 및 공급자 오류 본문은 기록하지 않습니다.
- 사용자 인증이 구현되기 전에는 실제 키를 넣은 서비스를 외부에 공개하지 않습니다. `.env`는 커밋하거나 디스코드에 공유하지 않습니다.

## 테스트

```bash
python -m pytest -v
```

HTTPX MockTransport로 공급자/모델 교체, 문맥 제한, 실패 상태, 타임아웃, 오류 응답 형식을 검증합니다. 테스트는 실제 API 키나 네트워크를 요구하지 않습니다. 이후 공급자에서 키를 발급받고 로컬에서 `/chat/sessions/1/messages`를 호출해 실제 연결을 별도로 확인합니다.
