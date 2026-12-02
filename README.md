# codyssey-b7-1

코디세이 7-1 텀프로젝트 — FastAPI 웹 기반 AI 챗봇

> 현재 상태: AI 호출 모듈, DB 모델, 화면, 회원가입·로그인이 합쳐졌습니다. 채팅 API의 로그인 보호와 대화 저장은 구현 전입니다.

## 프로젝트 개요
**코디세이 미션 용어 도우미** — 미션에 나오는 낯선 용어를 쉽게 풀어 주는 챗봇입니다.

- 문제 정의: 미션 설명에 처음 보는 용어가 많아, 무엇을 만들어야 하는지 파악하기 전에 막힙니다. 검색 결과는 설명이 길거나 미션 상황과 맞지 않을 때가 많습니다.
- 타겟 사용자: 코디세이 과정에서 미션을 수행하는 학습자, 특히 개발을 처음 배우는 사람
- 핵심 시나리오
  1. 회원가입 후 로그인합니다.
  2. 미션에서 본 용어를 질문합니다.
  3. 쉬운 설명을 받고, 같은 대화에서 이어서 질문합니다.
  4. 이전 대화를 다시 열어 확인합니다.
- 목표 답변 형식: 한 줄 뜻 → 일상 비유 → 미션에서 쓰이는 상황 → 헷갈리는 용어

## 실행 방법
Python 3.11 이상

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
uvicorn app.main:app --reload
```
- 화면: http://127.0.0.1:8000
- API 문서: http://127.0.0.1:8000/docs
- 테스트: `pytest`

## 환경 변수
`.env.example`을 `.env`로 복사한 뒤 값을 채웁니다. `.env`는 커밋하지 않습니다.

| 키 | 설명 | 기본값 |
| --- | --- | --- |
| `APP_ENV` | 실행 환경 이름 | `local` |
| `DATABASE_URL` | DB 주소 | `sqlite:///./chatbot.db` |
| `JWT_SECRET` | 로그인 토큰 서명 키. **필수**이며 32바이트 이상이어야 합니다. 없으면 로그인이 500 오류로 실패합니다. | 없음 |
| `JWT_EXPIRE_MINUTES` | 토큰 유효 시간(분) | `60` |
| `AI_API_KEY` | AI API 키 | 없음 |
| `AI_BASE_URL` | OpenAI 호환 API 주소 (`https://`만 허용) | 없음 |
| `AI_MODEL` | 사용할 모델 이름 | 없음 |
| `AI_TIMEOUT_SECONDS` | AI 응답 대기 시간(초) | `30` |
| `AI_CONTEXT_TURNS` | 함께 보낼 이전 대화 수 | `5` |

`JWT_SECRET` 생성: `python -c "import secrets; print(secrets.token_hex(32))"`

서버를 켤 때 `JWT_SECRET`이나 AI 설정이 비어 있으면 `config_warning` 로그가 남습니다. 키 이름만 기록하고 값은 기록하지 않습니다.

## 프로젝트 구조
```text
app/
  main.py        앱 시작점
  core/          설정, 로깅, 오류 처리
  api/           라우터, 인증 의존성
  schemas/       요청·응답 형식
  services/      AI 연동
  db/            DB 연결, 모델
  static/        화면
scripts/         DB 확인 SQL
tests/           테스트
docs/            API 명세, AI 클라이언트
Dockerfile       배포 이미지
docker-compose.yml  배포 실행 설정
```

## 시스템 구조
```mermaid
flowchart LR
  B[브라우저<br>HTML/CSS/JS] -->|HTTP JSON| F[FastAPI]
  F --> A[auth 라우터<br>회원가입·로그인]
  F --> C[chat 라우터<br>대화·질문]
  C --> S[services/ai.py]
  S -->|HTTPS| P[외부 AI API<br>OpenAI 호환]
  A --> D[(SQLite)]
  C --> D
```

| 구성 요소 | 역할 |
| --- | --- |
| `app/static/` | 로그인, 대화 목록, 채팅 화면 |
| `app/main.py` | 라우터 등록, 요청 로그, 시작할 때 테이블 생성 |
| `app/api/` | 요청을 받아 검증하고 응답 반환 |
| `app/services/ai.py` | AI API 호출, 시간 제한, 실패 처리 |
| `app/db/` | DB 연결과 테이블 정의 |

AI API 키는 서버에서만 사용하며 브라우저로 보내지 않습니다.
위 그림에서 라우터와 DB를 잇는 부분(회원 정보·대화 저장)은 구현 예정입니다.

## 문서
- [협업 컨벤션](CONTRIBUTING.md)
- [API 명세](docs/API.md)
- [AI 클라이언트](docs/AI_CLIENT.md)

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
  }
  messages {
    int id PK
    int session_id FK
    text question
    text answer
    datetime created_at
  }
```
- 질문과 답변 한 쌍을 `messages` 한 행에 저장합니다.
- 사용자 식별은 `messages` → `chat_sessions.user_id`로 연결합니다.
- 비밀번호는 원문이 아닌 해시를 저장하는 구조입니다.
- 상위 데이터를 삭제하면 하위 데이터도 함께 삭제됩니다.
- 시각은 UTC 기준입니다.

## DB 확인 가이드
`scripts/check_logs.sql`은 최근 대화 20건을 사용자 ID, 시각, 질문, 답변으로 보여줍니다.

```bash
# sqlite3 명령이 있을 때 (macOS, Linux, Git Bash)
sqlite3 chatbot.db < scripts/check_logs.sql

# sqlite3 명령이 없을 때 (Windows PowerShell 포함)
python -c "import sqlite3,pathlib; [print(r) for r in sqlite3.connect('chatbot.db').execute(pathlib.Path('scripts/check_logs.sql').read_text(encoding='utf-8'))]"
```
대화 저장 기능이 구현되기 전에는 결과가 비어 있습니다.

## 배포
Docker 이미지로 실행합니다.

먼저 서버에 `.env`를 만듭니다(`.env.example` 복사 후 값 입력). 그다음:

```bash
docker compose up -d --build
```
- 상태 확인: `http://<서버 주소>:8000/health`
- 로그 확인: `docker compose logs -f`
- 중지: `docker compose down` (DB 볼륨은 남습니다)
- compose 없이 직접 실행:
  ```bash
  docker build -t codyssey-chatbot .
  docker run -d --name chatbot --restart unless-stopped \
    --env-file .env -e DATABASE_URL=sqlite:////data/chatbot.db \
    -p 8000:8000 -v chatbot-data:/data codyssey-chatbot
  ```
- DB 확인: `docker exec chatbot python -c "import sqlite3,pathlib; [print(r) for r in sqlite3.connect('/data/chatbot.db').execute(pathlib.Path('scripts/check_logs.sql').read_text(encoding='utf-8'))]"`
- DB는 `chatbot-data` 볼륨에 남습니다. 호스팅 서비스를 쓸 때도 `/data`가 유지되는 디스크인지 확인합니다.
- **채팅 API에 로그인 보호(토큰 없으면 401)가 적용되기 전에는 배포 서버에 `AI_API_KEY`를 넣지 않습니다.**
- 서비스 URL: 배포 후 작성

## 팀 역할 및 작업 요약
| 이름 | 역할 | 작업 요약 |
| --- | --- | --- |
| 김문정 | 팀장 · 배포/통합 | 작성 예정 |
| 팀원 A | 인증 | 작성 예정 |
| 팀원 B | AI 연동 | 작성 예정 |
| 팀원 C | 데이터 | 작성 예정 |
| 팀원 D | 화면 | 작성 예정 |
