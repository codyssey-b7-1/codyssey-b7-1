-- 최근 대화 20건을 사용자·시간과 함께 확인한다. (컬럼은 app/db/models.py 기준)
-- 실행: sqlite3 chatbot.db < scripts/check_logs.sql
SELECT s.user_id, m.created_at, m.question, m.answer
FROM messages AS m
JOIN chat_sessions AS s ON s.id = m.session_id
ORDER BY m.created_at DESC
LIMIT 20;
