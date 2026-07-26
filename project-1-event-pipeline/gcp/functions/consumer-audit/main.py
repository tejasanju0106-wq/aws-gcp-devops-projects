import base64
import json
import functions_framework
from datetime import datetime, timezone
from google.cloud import firestore

db = firestore.Client()


def log_event(severity, message, job_id=None, **extra):
    entry = {"severity": severity, "message": message, "functionName": "consumer-audit"}
    if job_id:
        entry["jobId"] = job_id
    entry.update(extra)
    print(json.dumps(entry))


@functions_framework.cloud_event
def consumer_audit(cloud_event):
    try:
        data = cloud_event.data["message"]["data"]
        message_json = base64.b64decode(data).decode("utf-8")
        message = json.loads(message_json)

        job_id = message.get("jobId")
        email = message.get("email", "unknown")
        name = message.get("name", "unknown")

        log_event("INFO", "Received message", job_id=job_id, email=email)

        if not job_id:
            log_event("ERROR", "No jobId in message, cannot track stage status")
            return "OK"

        stage_ref = db.collection("jobs").document(job_id).collection("stages").document("audit")
        existing = stage_ref.get()

        if existing.exists and existing.to_dict().get("status") == "COMPLETED":
            log_event("INFO", "Already COMPLETED, skipping (idempotency)", job_id=job_id)
            return "OK"

        timestamp = datetime.now(timezone.utc).isoformat()
        log_event("INFO", "Writing audit log", job_id=job_id, name=name, email=email)

        db.collection("audit_logs").add({
            "jobId": job_id,
            "name": name,
            "email": email,
            "signedUpAt": timestamp,
        })

        stage_ref.set({
            "status": "COMPLETED",
            "startedAt": firestore.SERVER_TIMESTAMP,
            "completedAt": firestore.SERVER_TIMESTAMP,
            "errorMessage": None,
        })

        log_event("INFO", "Firestore write completed successfully", job_id=job_id)

        return "OK"

    except Exception as e:
        log_event("ERROR", f"FATAL ERROR: {type(e).__name__}: {str(e)}", job_id=locals().get("job_id"))
        raise