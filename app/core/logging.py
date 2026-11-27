import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def setup_logging() -> None:
    """로그 메시지는 `event_name key=value` 형태로 남긴다. 비밀값은 기록하지 않는다."""
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)


logger = logging.getLogger("chatbot")
