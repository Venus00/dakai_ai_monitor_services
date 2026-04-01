import logging
import threading
import time
from datetime import datetime, timezone
from typing import Dict, Optional

from config import STALE_TIMEOUT_SECONDS
from models import ServiceStatus, parse_job_id
from logger import get_job_logger

log = logging.getLogger("monitor")


class ServiceRegistry:
    def __init__(self, stale_timeout: int = STALE_TIMEOUT_SECONDS):
        self._services: Dict[str, ServiceStatus] = {}
        self._lock = threading.Lock()
        self._stale_timeout = stale_timeout
        self._start_sweeper()

    # ── Public API ────────────────────────────────────────────────────────────

    def upsert(self, job_id: str, rtsp_status: str, amqp_status: str, extra: dict) -> ServiceStatus:
        cam_analyse_id, cam_id = parse_job_id(job_id)
        with self._lock:
            if job_id not in self._services:
                self._services[job_id] = ServiceStatus(
                    job_id=job_id,
                    camera_analyse_id=cam_analyse_id or "",
                    camera_id=cam_id or "",
                )
                log.info("Registered new service: %s", job_id)
            svc = self._services[job_id]
            svc.update(rtsp_status, amqp_status, extra)
            get_job_logger(job_id).info(
                "rtsp=%-14s amqp=%-14s health=%s",
                svc.rtsp_status, svc.amqp_status, svc.health,
            )
            return svc

    def get(self, job_id: str) -> Optional[ServiceStatus]:
        with self._lock:
            return self._services.get(job_id)

    def all(self) -> list:
        with self._lock:
            return [s.to_dict() for s in self._services.values()]

    def summary(self) -> dict:
        with self._lock:
            counts: Dict[str, int] = {}
            for svc in self._services.values():
                counts[svc.health] = counts.get(svc.health, 0) + 1
            return {"total": len(self._services), "by_health": counts}

    # ── Stale sweep ───────────────────────────────────────────────────────────

    def sweep_stale(self):
        now = datetime.now(timezone.utc)
        with self._lock:
            for svc in self._services.values():
                if svc.last_seen is None:
                    continue
                age = (now - datetime.fromisoformat(svc.last_seen)).total_seconds()
                if age > self._stale_timeout and svc.health != "STALE":
                    svc.mark_stale()
                    get_job_logger(svc.job_id).warning("health=STALE  (no heartbeat for %.0fs)", age)

    def _start_sweeper(self):
        def _loop():
            while True:
                time.sleep(10)
                self.sweep_stale()

        threading.Thread(target=_loop, daemon=True, name="stale-sweeper").start()
