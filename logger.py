import logging
import os
import threading
from datetime import datetime
from typing import Optional

from config import LOG_ROOT, LOG_LEVEL, LOG_FORMAT, LOG_DATE_FMT

_formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FMT)
_job_loggers: dict[str, logging.Logger] = {}
_job_loggers_lock = threading.Lock()


class DailyRotatingFileHandler(logging.Handler):
    """
    Writes to  logs/<YYYY>/<MM>/<DD>/<filename>.log
    and rolls over to a new file automatically at midnight.
    """

    def __init__(self, filename: str):
        super().__init__()
        self._filename = filename          # e.g. "Dakaai_process..."
        self._current_date: Optional[str] = None
        self._file = None
        self._lock = threading.Lock()
        self._open_for_today()

    def _log_path(self, date_str: str) -> str:
        year, month, day = date_str.split("-")
        folder = os.path.join(LOG_ROOT, year, month, day)
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, f"{self._filename}.log")

    def _open_for_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._current_date:
            if self._file:
                self._file.close()
            self._current_date = today
            self._file = open(self._log_path(today), "a", encoding="utf-8")

    def emit(self, record: logging.LogRecord):
        try:
            msg = self.format(record)
            with self._lock:
                self._open_for_today()
                self._file.write(msg + "\n")
                self._file.flush()
        except Exception:
            self.handleError(record)

    def close(self):
        with self._lock:
            if self._file:
                self._file.close()
        super().close()


def get_job_logger(job_id: str) -> logging.Logger:
    """Return a logger that writes exclusively to logs/<YYYY>/<MM>/<DD>/<job_id>.log."""
    with _job_loggers_lock:
        if job_id not in _job_loggers:
            logger = logging.getLogger(f"status.{job_id}")
            logger.setLevel(LOG_LEVEL)
            handler = DailyRotatingFileHandler(filename=job_id)
            handler.setFormatter(_formatter)
            logger.addHandler(handler)
            logger.propagate = False   # keep HTTP / Flask logs out of this file
            _job_loggers[job_id] = logger
        return _job_loggers[job_id]


def setup_logging() -> logging.Logger:
    console = logging.StreamHandler()
    console.setFormatter(_formatter)
    logging.basicConfig(level=LOG_LEVEL, handlers=[console])
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    return logging.getLogger("monitor")
