# AI Client 연동 가이드

## 목적과 인터페이스

`app/services/ai.py`의 `async generate_answer(question, history, *, user_id=None) -> str`을 사용합니다. 기존 두 인자 호출도 호환됩니다.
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

## 용어 풀이와 시스템 프롬프트

- `app/data/terms.json`의 `term`, `meaning`, `category`를 UTF-8로 읽고 빈 필드·중복 용어·잘못된 JSON을 거부합니다.
- `app/services/terms.py`에서 학습 도우미 역할과 질문에 관련된 용어만 결합합니다. 시스템 메시지를 맨 앞에 한 번 넣고, 이전 대화와 현재 질문을 뒤에 둡니다.
- 용어집만 서버 프로세스에서 캐시합니다. 수정 후 서버를 재시작하세요. 질문과 별칭을 정규화해 직접 일치 용어를 먼저 찾고, 지시어가 있는 후속 질문은 최근 대화의 질문을 참조합니다. 관련 비교 용어를 보완하되 최대 6개, 참고 JSON 최대 1,600자로 제한합니다. 사용자 질문이나 전체 프롬프트를 캐시하지 않습니다. 추가 AI 호출이나 벡터 DB는 사용하지 않습니다.
- README 목표 형식: 한 줄 뜻 → 일상 비유 → 미션에서 쓰이는 상황 → 헷갈리는 용어. 비교 질문도 같은 네 제목을 쓰되 항목 안에서 두 용어를 나란히 설명하고, 후속 질문에는 필요한 내용만 간결히 답합니다. 검색 결과가 없는 기술 용어는 참고 정의를 찾지 못했다고 알리고 일반 지식으로 설명합니다. 검색은 별칭 기반이므로 미등록 여부를 단정하지 않습니다. 실제 구현과 가상 예시를 구분하도록 지시합니다. 답변의 사실 정확성·프롬프트 방어는 모델 성능에 따라 달라지므로 실제 응답을 확인합니다.
- 용어집이 누락되거나 잘못되면 AI 공급자 호출 없이 `502 AI_ERROR`를 반환하고 `reason=glossary_unavailable`을 기록합니다.

## 문맥, 오류, 운영

- `history`는 같은 사용자·세션의 이전 Q/A 쌍을 오래된 순서부터 전달해야 합니다. 최근 `AI_CONTEXT_TURNS`개만 포함하며 0이면 이전 문맥을 사용하지 않습니다. 채팅 라우터는 인증된 사용자의 본인 세션에서 최근 DB 대화를 읽어 전달합니다.
- 전체 AI 호출 제한 시간과 HTTP I/O 제한을 `AI_TIMEOUT_SECONDS`에 맞춥니다. 타임아웃은 `504 AI_TIMEOUT`, HTTP 오류/네트워크 오류/잘못된 응답은 `502 AI_ERROR`입니다.
- 공급자 호출 시작·성공·실패, 사용자 ID, 지연 시간, 실패 종류/HTTP 상태를 기록합니다. 사용자 ID는 인증된 서버 사용자에서 전달하고 AI 요청 본문에는 넣지 않습니다. 직접 호출은 `user_id=None`입니다. AI 호출별 `request_id`는 HTTP 요청 미들웨어 ID와 별개입니다. 질문·응답 원문, 키, 인증 헤더 및 공급자 오류 본문은 기록하지 않습니다.
- 시작 로그의 `system_prompt_chars`는 시스템 메시지의 문자 수입니다(토큰 수가 아님). 공급자가 `usage`를 반환하면 `ai_provider_usage`에 유효한 정수 `prompt_tokens`, `completion_tokens`, `total_tokens`만 기록합니다. 입력 토큰에는 대화 기록도 포함됩니다. 429는 기존 502 AI_ERROR로 처리하며 자동 재시도하지 않습니다. 실제 제한은 공급자별 RPM·TPM·일일 한도와 모델 설정에 따라 다르므로 배포 공급자는 팀 협의로 결정합니다.
- 현재 채팅 API에 JWT 인증이 적용되었습니다. 실제 키는 서버 환경 변수에서만 사용하고, 외부 배포 시 접근 제어·HTTPS·사용량 제한을 확인합니다. `.env`는 커밋하거나 디스코드에 공유하지 않습니다.

## 테스트

```bash
python -m pytest -v
```

HTTPX MockTransport로 공급자/모델 교체, 프롬프트 및 문맥 순서, 실패 상태, 타임아웃, 사용자 추적, 오류 응답 형식을 검증합니다. `tests/test_ai_integration.py`는 실제 회원가입·JWT 로그인·세션 권한·DB 저장/조회까지 검증하고 외부 공급자만 Mock으로 대체합니다. 자동화 테스트는 실제 API 키나 네트워크를 요구하지 않습니다.

## 실제 API 및 화면 검증 (로컬, 선택 실행)

1. 개인 `.env`에 공급자 키, 주소, 모델을 설정합니다. 값은 커밋하거나 공유하지 않습니다.
2. 프로젝트 루트에서 `python -m scripts.check_ai_live --case unregistered`를 실행하면 Kubernetes 질문 1회만 호출합니다. 참고 정의가 검색되지 않았다는 안내, 파드/클러스터의 정확한 설명, 헷갈리는 용어를 사람이 확인합니다. 전체 검증은 `python -m scripts.check_ai_live --case all --delay 10`으로 실행할 수 있으며 총 4회 호출합니다. `--case registered`, `--case comparison`, `--case followup`도 지원합니다(후속 질문은 선행 질문 포함 2회). 간격을 두어도 한도가 보장되지는 않습니다. PASS는 응답 수신을 뜻하며 사실 정확성을 보장하지 않습니다. 429가 발생하면 로그와 공급자 한도를 확인한 뒤 해당 항목만 다시 실행하세요.
3. `.env`에 32바이트 이상 `JWT_SECRET`을 설정하고 `python -m uvicorn app.main:app --reload`로 서버를 시작합니다.
4. `http://127.0.0.1:8000`에서 테스트 계정 회원가입·로그인 → 새 대화 → `JWT가 뭐야?` → `그럼 이걸 우리 프로젝트에서는 어떻게 써?` 순으로 질문합니다. 정의, 비유, 문맥이 올바른지 확인합니다.
5. 새로고침하고 대화 기록의 질문/답변/시각이 유지되는지 확인합니다. 다른 계정에서 동일 세션에 접근할 수 없어야 합니다.
6. 운영 로그에서 `ai_provider_call_success`, `message_save_success`를 확인합니다. 실패 로그는 자동화 테스트로도 검증됩니다. 실제 실패를 재현할 때는 로컬 테스트 환경만 사용하고 실제 키를 공유하지 않습니다.

실제 모델의 응답과 사용량은 공급자·모델별로 다를 수 있습니다. 검증 결과는 사용 모델, 날짜, 질문, 통과/실패 및 민감정보를 제외한 증빙으로 남기세요.
