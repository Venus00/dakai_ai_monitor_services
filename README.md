# Service Monitor

A lightweight Python service that does two things:

1. **Tracks camera-analysis services** identified by a structured job-id
2. **Exposes an HTTP API** where those services report their RTSP and AMQP connection status

---

## Job-ID format

Every monitored service is identified by a job-id built from two UUIDs:

```
Dakaai_process{cameraAnalyseId}{cameraId}
```

**Example:**
```
Dakaai_processc74c9a93-f084-4b84-bd08-55cc98599abf196df71b-9c8f-4eb9-bbdf-ab8e7e475b6f
              └─────────── cameraAnalyseId ──────────────┘└──────── cameraId ───────────┘
```

---

## Quick start

```bash
pip install flask
python monitor.py
```

Server starts on `http://0.0.0.0:8080`.

---

## API reference

### `POST /status`

A process reports its current RTSP and AMQP status. Creates the service entry on first call; updates it on subsequent calls.

**Request body (JSON):**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `job_id` | string | yes | Full job-id (`Dakaai_process...`) |
| `rtsp_status` | string | no | `CONNECTED` \| `DISCONNECTED` \| `ERROR` (default: `UNKNOWN`) |
| `amqp_status` | string | no | `CONNECTED` \| `DISCONNECTED` \| `ERROR` (default: `UNKNOWN`) |
| *(any)* | any | no | Extra fields are stored as-is |

**Example:**
```bash
curl -X POST http://localhost:8080/status \
  -H "Content-Type: application/json" \
  -d '{
    "job_id":      "Dakaai_processc74c9a93-f084-4b84-bd08-55cc98599abf196df71b-9c8f-4eb9-bbdf-ab8e7e475b6f",
    "rtsp_status": "CONNECTED",
    "amqp_status": "CONNECTED"
  }'
```

**Response (200):**
```json
{
  "job_id":             "Dakaai_processc74c9a93-...",
  "camera_analyse_id":  "c74c9a93-f084-4b84-bd08-55cc98599abf",
  "camera_id":          "196df71b-9c8f-4eb9-bbdf-ab8e7e475b6f",
  "rtsp_status":        "CONNECTED",
  "amqp_status":        "CONNECTED",
  "health":             "HEALTHY",
  "last_seen":          "2026-04-01T10:00:00.000000+00:00",
  "extra":              {}
}
```

---

### `GET /status/{job_id}`

Query the current status of a single service.

```bash
curl http://localhost:8080/status/Dakaai_processc74c9a93-f084-4b84-bd08-55cc98599abf196df71b-9c8f-4eb9-bbdf-ab8e7e475b6f
```

Returns `404` if the service has never reported.

---

### `GET /services`

List all registered services and their current status.

```bash
curl http://localhost:8080/services
```

---

### `GET /health`

Aggregated health summary across all services.

```bash
curl http://localhost:8080/health
```

**Response:**
```json
{
  "total": 3,
  "by_health": {
    "HEALTHY":   2,
    "DEGRADED":  1
  }
}
```

---

## Health states

| State | Condition |
|-------|-----------|
| `HEALTHY` | Both RTSP and AMQP are `CONNECTED` |
| `DEGRADED` | One connection is down but no explicit error |
| `UNHEALTHY` | Either connection reports `ERROR` |
| `STALE` | No heartbeat received within the stale timeout (default **60 s**) |
| `UNKNOWN` | Service registered but has not yet reported |

A background thread sweeps for stale services every **10 seconds**.

---

## Configuration

Edit the constants at the top of [monitor.py](monitor.py):

| Constant | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8080` | Listen port |
| `STALE_TIMEOUT_SECONDS` | `60` | Seconds before a silent service is marked STALE |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Project structure

```
monitor_services_ai/
├── monitor.py        # Main application
└── requirements.txt  # Python dependencies
```
