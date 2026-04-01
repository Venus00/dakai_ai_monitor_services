from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional


JOB_ID_PREFIX = "Dakaai_process"
_UUID_LEN = 36   # xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx


def make_job_id(camera_analyse_id: str, camera_id: str) -> str:
    return f"{JOB_ID_PREFIX}{camera_analyse_id}{camera_id}"


def parse_job_id(job_id: str) -> tuple[Optional[str], Optional[str]]:
    """Return (cameraAnalyseId, cameraId) parsed from a job_id, or (None, None)."""
    if not job_id.startswith(JOB_ID_PREFIX):
        return None, None
    rest = job_id[len(JOB_ID_PREFIX):]
    if len(rest) == _UUID_LEN * 2:
        return rest[:_UUID_LEN], rest[_UUID_LEN:]
    return rest, ""


@dataclass
class ServiceStatus:
    job_id: str
    camera_analyse_id: str
    camera_id: str
    rtsp_status: str = "UNKNOWN"    # CONNECTED | DISCONNECTED | ERROR
    amqp_status: str = "UNKNOWN"    # CONNECTED | DISCONNECTED | ERROR
    extra: dict = field(default_factory=dict)
    last_seen: Optional[str] = None  # ISO-8601 UTC
    health: str = "UNKNOWN"          # HEALTHY | DEGRADED | UNHEALTHY | STALE

    def update(self, rtsp_status: str, amqp_status: str, extra: dict):
        self.rtsp_status = rtsp_status.upper()
        self.amqp_status = amqp_status.upper()
        self.extra = extra
        self.last_seen = datetime.now(timezone.utc).isoformat()
        self._refresh_health()

    def _refresh_health(self):
        if self.rtsp_status == "CONNECTED" and self.amqp_status == "CONNECTED":
            self.health = "HEALTHY"
        elif "ERROR" in (self.rtsp_status, self.amqp_status):
            self.health = "UNHEALTHY"
        else:
            self.health = "DEGRADED"

    def mark_stale(self):
        self.health = "STALE"

    def to_dict(self) -> dict:
        return asdict(self)
