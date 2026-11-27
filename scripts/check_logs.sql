-- TODO(C): 모델 구현 후 컬럼을 맞춘다.
-- 실행: sqlite3 chatbot.db < scripts/check_logs.sql
SELECT s.user_id, m.created_at, m.question, m.answer
FROM messages AS m
JOIN chat_sessions AS s ON s.id = m.session_id
ORDER BY m.created_at DESC
LIMIT 20;
