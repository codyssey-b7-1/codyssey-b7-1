FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY scripts ./scripts

# SQLite 파일은 컨테이너를 다시 만들어도 남도록 /data 볼륨에 둔다.
ENV DATABASE_URL=sqlite:////data/chatbot.db
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 8000
# 호스팅 서비스가 PORT를 지정하면 그 값을 사용한다.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
