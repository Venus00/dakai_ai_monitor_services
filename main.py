from logger import setup_logging
from config import HOST, PORT, STALE_TIMEOUT_SECONDS, RESOURCE_POLL_INTERVAL
from api import app, registry
from resource_monitor import ResourceMonitor

log = setup_logging()

if __name__ == "__main__":
    log.info("Starting Service Monitor on %s:%d", HOST, PORT)
    log.info("Stale timeout: %ds  |  Resource poll: %ds", STALE_TIMEOUT_SECONDS, RESOURCE_POLL_INTERVAL)
    ResourceMonitor(registry)
    app.run(host=HOST, port=PORT)
