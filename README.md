# codyssey-b7-1

코디세이 7-1 텀프로젝트 — FastAPI 웹 기반 AI 챗봇

> 현재 상태: 기본 구조만 있습니다. 인증·DB 저장·AI 연동은 구현 전입니다.

## 프로젝트 개요
- 문제 정의: 작성 예정
- 타겟 사용자: 작성 예정
- 핵심 시나리오: 작성 예정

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
`APP_ENV`, `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_CONTEXT_TURNS`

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
docs/            API 명세
```

## 문서
- [협업 컨벤션](CONTRIBUTING.md)
- [API 명세](docs/API.md)

## 시스템 구조 / DB 구조 / 배포 / DB 확인 가이드
작성 예정

## 팀 역할 및 작업 요약
| 이름 | 역할 | 작업 요약 |
| --- | --- | --- |
| 김문정 | 팀장 · 배포/통합 | 작성 예정 |
| 팀원 A | 인증 | 작성 예정 |
| 팀원 B | AI 연동 | 작성 예정 |
| 팀원 C | 데이터 | 작성 예정 |
| 팀원 D | 화면 | 작성 예정 |
