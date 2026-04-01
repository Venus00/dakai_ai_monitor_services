"""
ResourceMonitor — polls every RESOURCE_POLL_INTERVAL seconds.
For each registered service that reported a `pid`, collects:
  - CPU usage     (psutil)
  - RAM usage     (psutil)
  - GPU memory    (pynvml, optional — skipped gracefully if no NVIDIA driver)
and writes the snapshot to the job's log file.

The monitored process must include its PID in the POST body:
  { "job_id": "...", "rtsp_status": "...", "amqp_status": "...", "pid": 1234 }
"""

import logging
import threading
import time
from typing import Optional

import psutil

from config import RESOURCE_POLL_INTERVAL
from logger import get_job_logger

log = logging.getLogger("monitor")

# ── optional GPU support via pynvml ──────────────────────────────────────────

try:
    import pynvml
    pynvml.nvmlInit()
    _GPU_COUNT = pynvml.nvmlDeviceGetCount()
    _GPU_HANDLES = [pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(_GPU_COUNT)]
    _GPU_AVAILABLE = True
    log.info("NVIDIA driver found — GPU monitoring enabled (%d device(s))", _GPU_COUNT)
except Exception:
    _GPU_AVAILABLE = False
    _GPU_COUNT = 0
    _GPU_HANDLES = []
    log.info("No NVIDIA driver / pynvml — GPU monitoring disabled")


def _gpu_mem_mb(pid: int) -> Optional[float]:
    """Return total GPU memory (MB) used by pid across all devices, or None."""
    if not _GPU_AVAILABLE:
        return None
    total = 0
    found = False
    for handle in _GPU_HANDLES:
        try:
            procs = pynvml.nvmlDeviceGetComputeRunningProcesses(handle)
            for p in procs:
                if p.pid == pid:
                    total += p.usedGpuMemory
                    found = True
        except Exception:
            pass
    return round(total / 1024 / 1024, 2) if found else 0.0


def _collect(pid: int) -> Optional[dict]:
    """Return resource snapshot for pid, or None if the process no longer exists."""
    try:
        proc = psutil.Process(pid)
        cpu = proc.cpu_percent(interval=0.2)          # % across all cores
        mem = proc.memory_info().rss / 1024 / 1024    # MB
        gpu = _gpu_mem_mb(pid)
        result = {
            "cpu_pct": round(cpu, 1),
            "ram_mb":  round(mem, 1),
        }
        if gpu is not None:
            result["gpu_mem_mb"] = gpu
        return result
    except psutil.NoSuchProcess:
        return None


class ResourceMonitor:
    def __init__(self, registry):
        self._registry = registry
        self._start()

    def _poll(self):
        services = self._registry.all()
        for svc in services:
            if not svc.get("job_id", "").startswith("Dakaai_process"):
                continue
            pid = svc.get("extra", {}).get("pid")
            if not pid:
                continue
            try:
                pid = int(pid)
            except (TypeError, ValueError):
                continue

            job_id = svc["job_id"]
            snapshot = _collect(pid)
            jlog = get_job_logger(job_id)

            if snapshot is None:
                jlog.warning("pid=%d  PROCESS NOT FOUND (may have crashed)", pid)
                log.warning("Process not found for %s  pid=%d", job_id, pid)
            else:
                gpu_part = (
                    f"  gpu_mem={snapshot['gpu_mem_mb']} MB"
                    if "gpu_mem_mb" in snapshot else ""
                )
                jlog.info(
                    "pid=%-8d  cpu=%-6s%%  ram=%-8s MB%s",
                    pid,
                    snapshot["cpu_pct"],
                    snapshot["ram_mb"],
                    gpu_part,
                )

    def _start(self):
        def _loop():
            while True:
                time.sleep(RESOURCE_POLL_INTERVAL)
                self._poll()

        threading.Thread(target=_loop, daemon=True, name="resource-monitor").start()
        log.info("Resource monitor started (interval=%ds)", RESOURCE_POLL_INTERVAL)
