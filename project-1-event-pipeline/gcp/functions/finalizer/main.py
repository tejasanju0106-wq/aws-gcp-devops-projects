import functions_framework
import json
from google.cloud import firestore
from cloudevents.http import CloudEvent

db = firestore.Client()

TERMINAL_STATES = {"COMPLETED", "FAILED"}


def log_event(severity, message, job_id=None, **extra):
    entry = {"severity": severity, "message": message, "functionName": "finalizer"}
    if job_id:
        entry["jobId"] = job_id
    entry.update(extra)
    print(json.dumps(entry))


@functions_framework.cloud_event
def finalizer(cloud_event: CloudEvent):
    job_id = None
    try:
        subject = cloud_event["subject"]
        parts = subject.split("/")
        job_id = parts[2]

        log_event("INFO", "Finalizer triggered", job_id=job_id, subject=subject)

        job_ref = db.collection("jobs").document(job_id)
        notification_ref = job_ref.collection("stages").document("notification")
        audit_ref = job_ref.collection("stages").document("audit")

        notification_doc = notification_ref.get()
        audit_doc = audit_ref.get()

        if not notification_doc.exists or not audit_doc.exists:
            log_event("INFO", "One or both stages don't exist yet, exiting", job_id=job_id)
            return "OK"

        notification_status = notification_doc.to_dict().get("status")
        audit_status = audit_doc.to_dict().get("status")

        log_event("INFO", "Stage statuses read", job_id=job_id, notificationStatus=notification_status, auditStatus=audit_status)

        if notification_status not in TERMINAL_STATES or audit_status not in TERMINAL_STATES:
            log_event("INFO", "Not both stages terminal yet, exiting", job_id=job_id)
            return "OK"

        if notification_status == "COMPLETED" and audit_status == "COMPLETED":
            overall_status = "COMPLETED"
        elif notification_status == "FAILED" and audit_status == "FAILED":
            overall_status = "FAILED"
        else:
            overall_status = "PARTIAL_FAILED"

        job_ref.update({
            "overallStatus": overall_status,
        })

        severity = "INFO" if overall_status == "COMPLETED" else "ERROR"
        log_event(severity, f"Job finalized as {overall_status}", job_id=job_id, overallStatus=overall_status)

        return "OK"

    except Exception as e:
        log_event("ERROR", f"FATAL ERROR in finalizer: {type(e).__name__}: {str(e)}", job_id=job_id)
        raise