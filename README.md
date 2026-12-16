<div align="center">

# 📖 코디세이 미션 용어 도우미

### 미션에 나오는 낯선 용어를 · 4단계로 쉽게 풀어 주는 · 로그인 기반 AI 챗봇 (FastAPI)

![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-SQLite%20%2B%20JWT-009688)
![Deploy](https://img.shields.io/badge/Deploy-Docker%20on%20OCI-F80000)

</div>

> 검색 결과처럼 길고 막연한 설명 대신, "한 줄 뜻 → 일상 비유 → 미션에서 쓰이는 상황 → 헷갈리는 용어" 순서로 처음 배우는 사람이 바로 이해하게 돕습니다.

**미션**: B7-1 · 웹 기반 AI 챗봇 서비스 개발 프로젝트 (Term Project)

- 서비스 URL: https://chat.cody-log.com (HTTP 직접 접속: http://168.110.36.126:8000)
- API 문서(Swagger): https://chat.cody-log.com/docs
- GitHub 저장소: https://github.com/codyssey-b7-1/codyssey-b7-1

## 프로젝트 개요

미션 설명에는 처음 보는 용어가 많아서, 무엇을 만들어야 하는지 파악하기 전에 막히는 일이 잦습니다. 검색해 보면 설명이 길거나 미션 상황과 맞지 않는 경우가 많습니다. 이 서비스는 코디세이 미션에 나오는 용어를 학습자의 눈높이에 맞춰 짧게 풀어 줍니다.

- 타겟 사용자: 코디세이 과정에서 미션을 수행하는 학습자, 특히 개발을 처음 배우는 사람
- 핵심 시나리오
  1. 회원가입 후 로그인합니다.
  2. 미션에서 본 용어를 질문합니다.
  3. 같은 대화에서 "그럼 A랑 B는 뭐가 달라?"처럼 이어서 질문합니다.
  4. 이전 대화를 다시 열어 확인하거나, 필요 없는 대화를 지웁니다.
- 답변 형식: ① 한 줄 뜻 → ② 일상 비유 → ③ 미션에서 쓰이는 상황 → ④ 헷갈리는 용어

설계 방향은 두 가지입니다. 첫째, AI가 아무 말이나 지어내지 않도록 **직접 만든 용어집(223개)에서 질문과 관련된 항목만 골라 프롬프트에 넣습니다.** 둘째, 서비스가 멈추지 않도록 **AI 호출에 시간 제한을 두고, 실패해도 사용자에게 안내 메시지를 돌려주며, 모든 단계를 로그로 남깁니다.**

## 주요 기능

| 영역 | 기능 |
| --- | --- |
| 인증 | 회원가입, 로그인(JWT, 유효 시간 60분), 비밀번호 bcrypt 해시 저장, 가입 비밀번호 규칙(ASCII 8~64자, 영문·숫자 각 1개 이상), 같은 이메일로 5번 실패하면 5분간 잠금 |
| 접근 제어 | 채팅·대화 목록 API는 로그인한 사용자만 사용, 토큰이 없거나 만료되면 401 |
| 챗봇 | 용어집 기반 프롬프트, 같은 대화의 최근 5개 Q/A를 문맥으로 전달, 4단계 답변 형식 보정 |
| 대화 관리 | 대화 만들기·목록·이어서 질문·삭제, 첫 질문으로 제목 자동 생성 |
| 화면 | 단일 페이지(HTML/CSS/JS), 라이트·다크 테마, 추천 질문 칩 6개(42개 중 무작위), 답변 복사, 타이핑 효과 |
| 안정성 | AI 호출 시간 제한(30초), 실패·시간 초과 안내, 입력 검증(빈 질문·500자 초과 차단, 가입 비밀번호 규칙) |
| 운영 | 요청·AI 호출·DB 저장 단계별 서버 로그, `/health` 상태 확인, 로그 확인용 SQL |

## 시스템 구조

```mermaid
flowchart LR
  B[브라우저<br>HTML/CSS/JS] -->|HTTPS| W[Caddy<br>인증서 자동 발급]
  W -->|HTTP JSON + Bearer 토큰| F[FastAPI]
  F --> A[auth 라우터<br>회원가입·로그인]
  F --> C[chat 라우터<br>대화·질문]
  C -->|토큰 검증| J[get_current_user]
  C --> S[services/ai.py]
  S --> T[용어집 검색<br>terms.json 223개]
  S -->|HTTPS| P[외부 AI API<br>OpenAI 호환]
  A --> D[(SQLite)]
  C --> D
```

| 구성 요소 | 역할 |
| --- | --- |
| `Caddyfile`, `docker-compose.yml` | HTTPS 진입점(Caddy), 앱 컨테이너 실행 |
| `app/static/` | 로그인, 대화 목록, 채팅 화면 |
| `app/main.py` | 라우터 등록, 요청 로그, 시작할 때 테이블 생성과 설정 점검 |
| `app/api/auth.py`, `deps.py` | 회원가입·로그인, JWT 발급과 검증 |
| `app/api/chat.py` | 대화·메시지 API, 본인 대화만 접근, 저장 성공·실패 로그 |
| `app/services/ai.py` | AI API 호출, 시간 제한, 실패 처리, 답변 형식 보정 |
| `app/services/terms.py` | 질문에 맞는 용어 선택, 시스템 프롬프트 구성 |
| `app/db/` | DB 연결과 테이블 정의 |

**질문 하나가 처리되는 흐름**: 질문 수신(로그인 확인) → 최근 5개 Q/A 조회 → 용어집에서 관련 용어 선택 → AI API 호출(서버에서만) → 답변 수신 → DB 저장 → 화면에 표시

AI API 키는 서버에서만 사용하며 브라우저로 보내지 않습니다.

## 개발 환경

- 언어/런타임: Python 3.11+ (배포 이미지는 Python 3.12), HTML5·CSS3·Vanilla JavaScript
- 프레임워크/DB: FastAPI, SQLAlchemy 2, SQLite
- 주요 라이브러리: uvicorn, httpx(AI 호출), PyJWT, bcrypt, pydantic-settings, pytest (`requirements.txt`에 버전 고정)
- 실행/배포 방식: 로컬은 `uvicorn`, 배포는 Docker Compose
- 배포 환경: Oracle Cloud Infrastructure(OCI) Always Free 인스턴스, Ubuntu 24.04 (ARM), Caddy로 HTTPS 적용(`chat.cody-log.com`)
- AI 공급자: Upstage Solar (`solar-pro4`). OpenAI 호환 API라서 `.env` 값만 바꾸면 다른 공급자로 바꿀 수 있습니다.

## 배포 & 실행 방법

### 로컬 실행

```bash
git clone https://github.com/codyssey-b7-1/codyssey-b7-1.git
cd codyssey-b7-1
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env  → 값 채우기
uvicorn app.main:app --reload
```

- 화면: http://127.0.0.1:8000
- 테스트: `pytest` (실제 AI 키 없이 실행됩니다)

### 환경 변수

`.env.example`을 `.env`로 복사한 뒤 값을 채웁니다. `.env`는 커밋하지 않습니다.

| 키 | 설명 | 기본값 |
| --- | --- | --- |
| `APP_ENV` | 실행 환경 이름 (`local`, `production`) | `local` |
| `DATABASE_URL` | DB 주소 | `sqlite:///./chatbot.db` |
| `JWT_SECRET` | 로그인 토큰 서명 키. **필수**, 32바이트 이상 | 없음 |
| `JWT_EXPIRE_MINUTES` | 토큰 유효 시간(분) | `60` |
| `AI_API_KEY` | AI API 키 | 없음 |
| `AI_BASE_URL` | OpenAI 호환 API 주소 (`https://`만 허용) | 없음 |
| `AI_MODEL` | 사용할 모델 이름 | 없음 |
| `AI_TIMEOUT_SECONDS` | AI 응답 대기 시간(초) | `30` |
| `AI_CONTEXT_TURNS` | 함께 보낼 이전 대화 수 | `5` |

- `JWT_SECRET` 생성: `python -c "import secrets; print(secrets.token_hex(32))"`
- 서버를 켤 때 `JWT_SECRET`이나 AI 설정이 비어 있으면 `config_warning` 로그가 남습니다. 키 이름만 기록하고 값은 기록하지 않습니다.

### 서버 배포 (Docker Compose)

Docker가 설치된 리눅스 서버에서 실행합니다.

```bash
git clone -b develop https://github.com/codyssey-b7-1/codyssey-b7-1.git
cd codyssey-b7-1
cp .env.example .env
nano .env                        # APP_ENV=production, JWT_SECRET, AI_* 값 입력
docker compose up -d --build
curl http://localhost:8000/health   # {"status":"ok"}
```

- 서버 방화벽(클라우드 보안 목록과 OS 방화벽)에서 TCP 8000(앱 직접 접속), 80·443(HTTPS) 포트를 열어야 외부에서 접속됩니다.
- HTTPS: `caddy` 컨테이너가 `Caddyfile`의 도메인(`chat.cody-log.com`)으로 인증서를 자동 발급·갱신하고 요청을 `chatbot:8000`으로 전달합니다. 도메인의 DNS A 레코드가 서버 IP를 가리켜야 합니다.
- 코드를 갱신할 때: `git pull && docker compose up -d --build`
- 로그 확인: `docker compose logs -f` / 중지: `docker compose down` (DB 볼륨은 남습니다)
- DB 파일은 Docker 볼륨 `chatbot-data`(`/data/chatbot.db`)에 저장되어 컨테이너를 다시 만들어도 유지됩니다.
- `restart: unless-stopped` 설정으로 서버가 재부팅돼도 자동으로 다시 시작합니다.

## API 명세

오류 응답 형식은 항상 `{"error": "코드", "message": "안내문"}`입니다. 인증이 필요한 API는 `Authorization: Bearer <access_token>` 헤더를 사용합니다. 전체 규칙은 [docs/API.md](docs/API.md)에 있습니다.

| 메서드 | 경로 | 인증 | 설명 |
| --- | --- | --- | --- |
| GET | `/health` | X | 서버 상태 확인 |
| POST | `/auth/signup` | X | 회원가입 |
| POST | `/auth/login` | X | 로그인, 토큰 발급 |
| POST | `/chat/sessions` | O | 새 대화 만들기 |
| GET | `/chat/sessions` | O | 내 대화 목록 (최근 순) |
| POST | `/chat/sessions/{id}/messages` | O | 질문하고 AI 답변 받기 |
| GET | `/chat/sessions/{id}/messages` | O | 대화 내역 조회 (오래된 순) |
| DELETE | `/chat/sessions/{id}` | O | 대화 삭제 (화면에서만 숨김) |

회원가입 비밀번호는 공백 없는 ASCII(영문·숫자·특수문자) 8~64자이고 영문과 숫자를 각각 1개 이상 포함해야 합니다(한글·이모티콘 불가). 로그인에는 이 규칙을 적용하지 않아 기존 계정도 로그인할 수 있습니다.

### 요청·응답 예시

```bash
BASE=https://chat.cody-log.com

# 1. 회원가입
curl -X POST $BASE/auth/signup -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password1234"}'
# 201 {"id":1,"email":"user@example.com"}

# 2. 로그인 → 토큰 발급
curl -X POST $BASE/auth/login -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password1234"}'
# 200 {"access_token":"<JWT>","token_type":"bearer"}

# 3. 새 대화 만들기
curl -X POST $BASE/chat/sessions -H "Authorization: Bearer <JWT>"
# 201 {"id":1,"title":"새 대화","created_at":"2026-12-07T09:00:00Z"}

# 4. 질문하기
curl -X POST $BASE/chat/sessions/1/messages \
  -H "Authorization: Bearer <JWT>" -H "Content-Type: application/json" \
  -d '{"question":"API가 뭐야?"}'
# 201 {"id":1,"session_id":1,"question":"API가 뭐야?",
#      "answer":"① 한 줄 뜻\n...","created_at":"2026-12-07T09:00:07Z"}
```

답변(`answer`)의 내용은 AI가 만들기 때문에 호출마다 다릅니다.

### 오류 응답 예시

```bash
# 토큰 없이 질문 → 401
# {"error":"UNAUTHORIZED","message":"로그인이 필요합니다."}

# 빈 질문 → 422
# {"error":"INVALID_INPUT","message":"입력값을 확인해 주세요."}

# AI 응답 시간 초과 → 504 (이때 질문은 저장되지 않습니다)
# {"error":"AI_TIMEOUT","message":"현재 응답이 지연되고 있어요. 잠시 후 다시 시도해 주세요."}
```

| 상태 | 코드 | 상황 |
| --- | --- | --- |
| 401 | `INVALID_CREDENTIALS` | 로그인 실패 (이메일 없음과 비밀번호 틀림을 구분하지 않음) |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료·위조 |
| 404 | `NOT_FOUND` | 없는 대화 또는 남의 대화 |
| 409 | `DUPLICATE_EMAIL` | 이미 가입된 이메일 |
| 429 | `TOO_MANY_ATTEMPTS` | 같은 이메일로 로그인 5번 실패 후 5분 잠금 (맞는 비밀번호도 거절) |
| 422 | `INVALID_INPUT` | 빈 질문, 500자 초과, 이메일 형식 오류, 가입 비밀번호 규칙 위반 |
| 502 | `AI_ERROR` | AI API 실패, 설정 누락 |
| 504 | `AI_TIMEOUT` | AI API 시간 초과 |
| 500 | `DB_ERROR` | 저장 실패 (저장 내용은 되돌림) |

## DB 구조

```mermaid
erDiagram
  users ||--o{ chat_sessions : "has"
  chat_sessions ||--o{ messages : "has"
  users {
    int id PK
    string email UK
    string password_hash
    datetime created_at
  }
  chat_sessions {
    int id PK
    int user_id FK
    string title
    datetime created_at
    datetime deleted_at
  }
  messages {
    int id PK
    int session_id FK
    text question
    text answer
    datetime created_at
  }
```

- 질문과 답변 한 쌍을 `messages` 한 행에 저장합니다. 최소 추적 필드인 사용자 식별(`chat_sessions.user_id`), 생성 시각, 질문, 응답이 모두 들어갑니다.
- 비밀번호는 원문이 아니라 bcrypt 해시(`password_hash`)만 저장합니다.
- 대화를 삭제하면 `chat_sessions.deleted_at`에 시각만 기록하고 목록·조회에서 숨깁니다. 질문과 답변은 로그로 남습니다.
- 시각은 UTC 기준입니다.

## DB 확인 가이드

사용자 기준으로 대화 로그를 확인하는 방법이 두 가지 있습니다.

**1. 내 대화 조회 API** — 로그인한 사용자가 자기 대화만 JSON으로 조회합니다.

```bash
curl $BASE/chat/sessions -H "Authorization: Bearer <JWT>"
curl $BASE/chat/sessions/1/messages -H "Authorization: Bearer <JWT>"
```

**2. 확인용 SQL** — `scripts/check_logs.sql`은 최근 대화 20건을 사용자 ID, 시각, 질문, 답변으로 보여줍니다. 삭제한 대화도 포함됩니다.

```bash
# 로컬 (sqlite3가 있을 때: macOS, Linux, Git Bash)
sqlite3 chatbot.db < scripts/check_logs.sql

# 로컬 (sqlite3가 없을 때: Windows PowerShell 포함)
python -c "import sqlite3,pathlib; [print(r) for r in sqlite3.connect('chatbot.db').execute(pathlib.Path('scripts/check_logs.sql').read_text(encoding='utf-8'))]"

# 배포 서버 (Docker 컨테이너 안의 DB)
docker exec chatbot python -c "import sqlite3,pathlib; [print(r) for r in sqlite3.connect('/data/chatbot.db').execute(pathlib.Path('scripts/check_logs.sql').read_text(encoding='utf-8'))]"
```

### 서버 로그 확인

`docker compose logs -f` 또는 로컬 터미널에서 아래 이벤트를 볼 수 있습니다. 질문·답변 원문, 비밀번호, 토큰, API 키는 기록하지 않습니다.

```text
INFO request_received request_id=ab12cd34 method=POST path=/chat/sessions/1/messages
INFO ai_call_start user_id=12 session_id=1 history_turns=2
INFO ai_call_success user_id=12 session_id=1
INFO message_save_success user_id=12 session_id=1 message_id=987
INFO request_completed request_id=ab12cd34 method=POST path=/chat/sessions/1/messages status=201 latency_ms=5230
```

| 단계 | 이벤트 이름 |
| --- | --- |
| 요청 수신·종료 | `request_received`, `request_completed` (처리 결과와 소요 시간 포함) |
| AI 호출 | `ai_call_start`, `ai_call_success`, `ai_call_failure` (실패 종류, 사용자 ID, 지연 시간), `ai_provider_usage` (공급자가 알려 준 토큰 사용량) |
| DB 저장 | `message_save_success`, `message_save_failure`, `session_save_success` |
| 인증 | `signup_success`, `login_success`, `login_fail`, `login_blocked`, `auth_token_invalid` |
| 설정 | `config_warning` (서버 시작 시 빠진 설정의 키 이름) |

## 민감정보 관리

- API 키, JWT 비밀키는 코드와 문서에 쓰지 않고 환경 변수(`.env`)로만 관리합니다.
- `.gitignore`에 `.env`와 `.env.*`를 넣어 저장소에 올라가지 않게 했습니다. 키 이름만 담은 `.env.example`은 예외로 올립니다.
- 로컬 DB 파일(`*.db`)과 로그(`*.log`)도 `.gitignore`로 제외합니다.
- AI API는 서버에서만 호출하므로 키가 브라우저로 전달되지 않습니다.
- 서버 시작 시 비어 있는 설정은 값이 아니라 키 이름만 로그로 알립니다.

## 프로젝트 구조

```text
app/
  main.py        앱 시작점
  core/          설정, 로깅, 오류 처리
  api/           라우터(auth, chat), 인증 의존성
  schemas/       요청·응답 형식과 입력 검증
  services/      AI 연동, 용어 선택, 답변 형식 보정
  data/          용어집(terms.json)
  db/            DB 연결, 모델
  static/        화면 (index.html, style.css, js/)
scripts/         DB 확인 SQL, 실제 AI 호출 점검 스크립트
tests/           테스트
docs/            API 명세, AI 클라이언트 설명
Dockerfile, docker-compose.yml, Caddyfile   배포 설정(앱 컨테이너, HTTPS)
```

- `app/data/terms.json`: 챗봇이 참고하는 미션 용어집(223개). 수정한 뒤 서버를 다시 시작해야 반영됩니다.
- `app/services/answer_format.py`: AI가 단계 제목 없이 ①②③④만 보낸 답변에 제목을 붙여 형식을 맞춥니다.
- `scripts/check_ai_live.py`: 실제 AI 키로 몇 가지 질문을 직접 호출해 보는 점검 도구입니다. 테스트(`pytest`)에는 포함되지 않습니다.

## 협업 방식

- 브랜치: `feature/*`, `fix/*`, `docs/*` → `develop` → `main`. `main`과 `develop`에는 직접 push할 수 없고 GitHub 규칙(Ruleset)으로 막아 두었습니다.
- PR: 병합하려면 다른 팀원의 승인이 1명 필요하고(작성자 본인은 승인할 수 없습니다), 팀 규칙에 따라 **Merge commit**으로 병합합니다(Squash 금지). PR #1~#22, #24~#34가 이 방식으로 병합됐습니다(#23은 닫았습니다).
- 커밋: `feat:`, `fix:`, `docs:`처럼 타입을 앞에 붙입니다.
- 자세한 규칙: [CONTRIBUTING.md](CONTRIBUTING.md)

## 팀 역할 및 작업 요약

커밋 수는 `develop` 브랜치의 병합 커밋을 제외한 개수이고, `git log`와 GitHub PR 기록으로 확인할 수 있습니다.

| 이름(GitHub ID) | 역할 | 커밋 | PR | 작업 요약 |
| --- | --- | --- | --- | --- |
| 김문정(`segretoo`) | 팀장 · 배포/통합 | 46 | [#2](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/2), [#5](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/5), [#7](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/7), [#13](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/13), [#14](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/14), [#15](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/15), [#16](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/16), [#17](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/17), [#18](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/18), [#19](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/19), [#20](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/20), [#21](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/21), [#22](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/22), [#25](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/25), [#27](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/27), [#28](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/28), [#29](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/29), [#30](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/30), [#34](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/34) | 프로젝트 기본 구조·컨벤션·API 초안, 용어집 223개 작성, 요청 로그·설정 경고, Docker 배포와 OCI 서버 배포, 대화 삭제 API, 프롬프트 지침 보강(주제 이탈 거절·존댓말·용어집 밖 질문 안내), 답변 가독성·형식 보정, 터미널 테마 UI, HTTPS 적용(Caddy·도메인 연결), README·문서 정리 |
| 신지섭(`tlswltjq`) | 데이터 | 16 | [#3](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/3), [#8](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/8) | `users`·`chat_sessions`·`messages` 모델, 외래 키 검사, 대화·메시지 저장·조회, 남의 대화 404 처리, 최근 대화 문맥 전달, 저장 성공·실패 로그와 롤백, 테스트 |
| 장양환(`surilog`) | 인증 | 22 | [#6](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/6), [#10](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/10), [#24](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/24), [#26](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/26), [#33](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/33) | bcrypt 비밀번호 해시, JWT 발급·검증, 회원가입·로그인 API, 이메일·비밀번호 입력 검증(가입 비밀번호 규칙 포함), 채팅 API 로그인 보호(`get_current_user`), 로그인 시도 제한(같은 이메일 5회 실패 시 5분 잠금, 429)과 동시 요청 우회 수정, 테스트 |
| 김남섭(`rye6837-web`) | 화면 | 16 | [#4](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/4), [#9](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/9), [#32](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/32) | 로그인·채팅 화면, 라이트·다크 테마, API 클라이언트와 토큰 저장, 대화 목록·메시지 렌더링, 입력 검증과 오류 안내(가입 비밀번호 규칙 안내 포함), 키보드 접근성, 답변 복사 |
| 김민아(`mina1016`) | AI 연동 · 프롬프트 최적화 | 14 | [#1](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/1), [#11](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/11), [#12](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/12), [#31](https://github.com/codyssey-b7-1/codyssey-b7-1/pull/31) | OpenAI 호환 멀티 모델 AI 클라이언트, 시간 제한·예외 처리, 용어집 기반 시스템 프롬프트와 대화 문맥 관리, 관련 용어 검색 기반 프롬프트 최적화, 사용자별 AI 호출 실패 및 토큰 사용량 로깅, 자동화·통합 테스트, 실제 AI API 호출 검증, 기술 문서 작성 |

`git log`에서 작성자 이름이 GitHub ID와 다르게 보이는 경우: `Moonjeong Kim` = `segretoo`, `Jiseop, Shin` = `tlswltjq`, `namsup`·`rye6837` = `rye6837-web`, `yanghwan` = `surilog` (GitHub 웹에서 병합할 때 찍히는 이름 포함)

## 학습 목표 & 설명

**Q. FastAPI로 웹 서비스를 어떻게 구성했나요?**
**기능별 라우터로 요청을 받고, 서비스·DB 계층에 일을 넘기는 구조입니다.**

- `app/main.py`에서 `auth`, `chat` 라우터를 등록하고, 같은 서버가 화면(`static/`)도 함께 제공합니다.
- 요청·응답 형식은 `app/schemas`의 Pydantic 모델이 검증하고, 오류는 `AppError` 하나로 모아 `{"error","message"}` 형식으로 통일합니다.
- 브라우저는 `fetch`로 JSON API를 호출합니다. 토큰은 `Authorization: Bearer` 헤더로 보냅니다.

**Q. 인증 상태에 따른 접근 제어는 왜, 어떻게 적용했나요?**
**챗봇은 AI 호출 비용과 개인 대화 기록이 걸려 있어서 로그인한 사용자만 쓰도록 `get_current_user`로 막았습니다.**

- 로그인하면 JWT(`sub`=사용자 ID, 유효 60분)를 발급하고, 채팅 API는 매 요청마다 서명·만료를 검증합니다. 알고리즘을 고정해 `alg=none` 같은 바꿔치기를 막습니다.
- 비밀번호는 `bcrypt` 해시로만 저장하고, 로그인 실패 시 이메일 없음과 비밀번호 틀림을 같은 메시지로 응답합니다.
- 가입 비밀번호는 서버(`PASSWORD_PATTERN`)와 화면(`auth.js`)이 같은 규칙(ASCII 8~64자, 영문·숫자 각 1개 이상)으로 검사합니다. ASCII만 허용해 글자 수와 바이트 수가 같아지므로 bcrypt의 72바이트 제한도 항상 지킵니다. 로그인에는 적용하지 않아 기존 계정이 막히지 않습니다.
- 대화는 `user_id`로 소유자를 확인합니다. 남의 대화 번호로 요청하면 존재 여부를 알려 주지 않으려고 404를 돌려줍니다.
- JWT를 고른 이유: 서버에 세션 저장소를 따로 두지 않아도 되고, 화면과 API가 분리된 구조에서 헤더 하나로 인증하기 쉽습니다.

**Q. "질문 수신 → AI 호출 → 응답 → 로그 저장" 흐름은 어떻게 동작하나요?**
**`send_message` 한 곳에서 순서대로 처리하고, AI 답변을 받은 뒤에만 DB에 저장합니다.**

- 본인 대화인지 확인한 뒤 같은 대화의 최근 `AI_CONTEXT_TURNS`(5)개 Q/A를 오래된 순으로 읽어 문맥으로 보냅니다.
- `terms.py`가 질문에서 관련 용어를 최대 6개 골라 시스템 프롬프트에 넣고, `ai.py`가 서버에서 AI API를 호출합니다.
- 질문과 답변은 `messages` 한 행으로 한 번에 저장합니다. 첫 질문이면 질문 앞 24자로 대화 제목도 정합니다.
- 실패한 질문은 저장하지 않아서 문맥에 잘못된 기록이 쌓이지 않습니다.

**Q. 대화 로그를 사용자 기준으로 어떻게 누적·조회하게 만들었나요?**
**`users → chat_sessions → messages`로 연결하고, 모든 조회에 `user_id` 조건을 걸었습니다.**

- 사용자 식별·시각·질문·답변이 한 번에 남아서 `scripts/check_logs.sql` 하나로 최근 대화를 사용자별로 볼 수 있습니다.
- 사용자가 대화를 지워도 `deleted_at`만 기록하고 `messages`는 남겨 두므로, 화면에서는 사라져도 운영자는 로그로 추적할 수 있습니다.
- SQLite의 외래 키 검사를 켜서 사용자 없이 대화가 저장되는 일을 막았습니다.

**Q. AI 실패·시간 초과에도 서비스가 죽지 않게 하려면 어떻게 했나요?**
**호출에 시간 제한을 두고, 모든 실패를 `AppError`로 바꿔 사용자에게 안내하고, 원인은 로그로 남깁니다.**

- 전체 호출 시간과 HTTP 대기 시간을 `AI_TIMEOUT_SECONDS`(30초)에 맞춥니다.
- 시간 초과는 `504 AI_TIMEOUT`, 네트워크·HTTP 오류·응답 형식 오류·설정 누락은 `502 AI_ERROR`로 응답하고, 서버 프로세스는 계속 동작합니다.
- `ai_call_failure` 로그에 사용자 ID, 지연 시간, 실패 종류를 남깁니다. 질문·답변 원문과 키는 남기지 않습니다.
- DB 저장이 실패하면 롤백하고 `500 DB_ERROR`와 `message_save_failure` 로그를 남깁니다.

**Q. 브랜치 전략과 PR 협업은 어떻게 운영했나요?**
**`feature/*` → `develop` → `main`으로 나누고, 직접 push를 규칙으로 막아 PR 기록이 남게 했습니다.**

- GitHub Ruleset으로 `main`·`develop`의 직접 push와 삭제를 막고, PR 병합에 승인 1명을 요구했습니다. 작성자는 자기 PR을 승인할 수 없어서 항상 다른 팀원의 리뷰를 거칩니다. 병합 방식은 팀 규칙으로 Merge commit만 쓰기로 했습니다.
- 담당 영역(인증·AI·데이터·화면·배포)별로 브랜치를 나눠 PR 33개(#23 제외 #1~#34)가 병합됐고, 다른 담당의 파일을 고칠 때는 미리 알립니다.
- 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md), API 변경은 [docs/API.md](docs/API.md)에 함께 기록했습니다.

## 배운 것 & 마무리

> 이 프로젝트를 통해 답할 수 있게 된 질문: **"리눅스, 웹, DB, AI API를 하나의 흐름으로 이어 실제로 접속되는 서비스를 어떻게 만드는가?"**

- **백엔드** — FastAPI 라우팅, Pydantic 입력 검증, 의존성 주입(`Depends`), 공통 오류 응답
- **인증·보안** — JWT, bcrypt, Bearer 헤더, 본인 데이터만 조회, 키를 코드 밖(`.env`)에서 관리
- **데이터** — SQLAlchemy 모델 관계, 외래 키, 소프트 삭제(`deleted_at`), 트랜잭션 롤백
- **AI 연동** — OpenAI 호환 API, 시간 제한, 문맥 구성(최근 N개 Q/A), 용어집 기반 프롬프트
- **운영·배포** — 단계별 로그, Docker·Docker Compose, 볼륨, 클라우드 보안 목록과 OS 방화벽
- **협업** — 브랜치 전략, PR 리뷰, 컨벤션 문서화

## 참고 / 트러블슈팅

- **AI 응답 시간**: 질문 한 번에 보통 5~7초 걸립니다. 외부 AI API를 호출하는 시간이며 제한 시간은 30초입니다.
- **답변 형식 흔들림**: AI가 가끔 단계 제목을 빼거나 이름을 바꿔 답합니다. 프롬프트로 형식을 요구하고, 제목 없이 ①~④만 온 답변은 서버가 `answer_format.py`로 제목을 붙입니다. 모델 특성상 100% 보장은 못 하므로 화면에서도 `이름: 내용` 형태의 줄을 강조해 읽기 쉽게 보여줍니다.
- **용어집 밖의 질문**: 용어집에 없는 용어(예: Kubernetes)는 "참고 정의를 찾지 못했다"고 알린 뒤 일반 지식으로 설명합니다.
- **대화 전환 중 응답**: 한 대화가 응답을 기다리는 중에도 다른 대화에서 질문할 수 있도록 대화별로 전송 상태를 따로 관리합니다.
- **서버 접속이 안 될 때**: 클라우드 보안 목록의 8000·80·443 포트와 서버 OS 방화벽(`iptables`) 둘 다 열려 있어야 합니다.
- **HTTPS**: 서비스 URL은 Caddy가 인증서를 자동 발급·갱신하는 HTTPS(`chat.cody-log.com`)입니다. 대비용으로 열어 둔 `http://서버IP:8000`은 암호화되지 않으므로 사용할 때는 HTTPS 주소를 권장합니다.
- **비밀번호 규칙 안내**: 서버는 규칙을 어긴 가입 요청에 `INVALID_INPUT`(422) 한 가지로만 응답합니다. 어떤 규칙에 걸렸는지는 화면의 안내 문구가 먼저 알려 줍니다.
- **로그인 잠금**: 실패 횟수는 서버 메모리에 저장해서 서버를 다시 시작하면 초기화됩니다. 다른 사람이 내 이메일로 5번 틀려도 5분간 로그인할 수 없습니다(IP가 아니라 이메일 기준).
- **무료 인스턴스**: Always Free 인스턴스는 사용량이 오래 낮으면 회수될 수 있어서, 평가 기간에는 주기적으로 접속해 상태를 확인합니다.
