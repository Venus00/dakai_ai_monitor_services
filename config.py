import logging

HOST = "0.0.0.0"
PORT = 8080
STALE_TIMEOUT_SECONDS = 60       # mark service as STALE if no heartbeat within this window
RESOURCE_POLL_INTERVAL = 60      # seconds between CPU/RAM/GPU snapshots
LOG_LEVEL = logging.INFO
LOG_ROOT = "logs"            # root folder: logs/<YYYY>/<MM>/<DD>/monitor.log
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
LOG_DATE_FMT = "%Y-%m-%dT%H:%M:%S"
