from flask import Flask, request, jsonify

from models import JOB_ID_PREFIX
from registry import ServiceRegistry

app = Flask(__name__)
registry = ServiceRegistry()


@app.post("/status")
def post_status():
    """
    POST /status
    {
        "job_id":      "Dakaai_process<cameraAnalyseId><cameraId>",
        "rtsp_status": "CONNECTED",
        "amqp_status": "CONNECTED",
        ...extra fields...
    }
    """
    body = request.get_json(silent=True) or {}

    job_id = body.get("job_id", "").strip()
    if not job_id:
        return jsonify({"error": "job_id is required"}), 400
    if not job_id.startswith(JOB_ID_PREFIX):
        return jsonify({"error": f"job_id must start with '{JOB_ID_PREFIX}'"}), 400

    rtsp_status = body.get("rtsp_status", "UNKNOWN")
    amqp_status = body.get("amqp_status", "UNKNOWN")
    extra = {k: v for k, v in body.items() if k not in ("job_id", "rtsp_status", "amqp_status")}

    svc = registry.upsert(job_id, rtsp_status, amqp_status, extra)
    return jsonify(svc.to_dict()), 200


@app.get("/status/<path:job_id>")
def get_status(job_id: str):
    """GET /status/<job_id>  — query a single service"""
    svc = registry.get(job_id)
    if svc is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(svc.to_dict()), 200


@app.get("/services")
def list_services():
    """GET /services  — list all registered services"""
    return jsonify(registry.all()), 200


@app.get("/health")
def health():
    """GET /health  — aggregated health summary"""
    return jsonify(registry.summary()), 200
