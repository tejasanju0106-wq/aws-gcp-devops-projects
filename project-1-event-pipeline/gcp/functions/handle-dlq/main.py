import base64
import json
import functions_framework
from google.cloud import firestore

db = firestore.Client()


def log_event(severity, message, job_id=None, **extra):
    entry = {"severity": severity, "message": message, "functionName": "handle-dlq"}
    if job_id:
        entry["jobId"] = job_id
    entry.update(extra)
    print(json.dumps(entry))


def _handle_failure(cloud_event, stage_name):
    job_id = None
    try:
        data = cloud_event.data["message"]["data"]
        message_json = base64.b64decode(data).decode("utf-8")
        message = json.loads(message_json)

        job_id = message.get("jobId")
        email = message.get("email", "unknown")

        log_event("WARNING", f"DLQ message received for stage={stage_name}", job_id=job_id, stage=stage_name)

        if not job_id:
            log_event("ERROR", "No jobId in DLQ message, cannot mark stage as failed", stage=stage_name)
            return "OK"

        stage_ref = db.collection("jobs").document(job_id).collection("stages").document(stage_name)
        stage_ref.set({
            "status": "FAILED",
            "startedAt": firestore.SERVER_TIMESTAMP,
            "completedAt": firestore.SERVER_TIMESTAMP,
            "errorMessage": f"Message exceeded max delivery attempts and landed in {stage_name}-dlq-topic",
        })

        log_event(
            "ERROR",
            f"Job permanently failed at stage={stage_name} after exhausting retries",
            job_id=job_id,
            stage=stage_name,
            email=email,
        )

        return "OK"

    except Exception as e:
        log_event("ERROR", f"FATAL ERROR in handle-dlq ({stage_name}): {type(e).__name__}: {str(e)}", job_id=job_id, stage=stage_name)
        raise


@functions_framework.cloud_event
def handle_notification_dlq(cloud_event):
    return _handle_failure(cloud_event, "notification")


@functions_framework.cloud_event
def handle_audit_dlq(cloud_event):
    return _handle_failure(cloud_event, "audit")