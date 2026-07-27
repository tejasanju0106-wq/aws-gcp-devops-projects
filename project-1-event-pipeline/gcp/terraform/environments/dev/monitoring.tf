resource "google_monitoring_notification_channel" "email_alerts" {
  display_name = "Project 1 Email Alerts"
  type         = "email"
  labels = {
    email_address = "tejasanju430@gmail.com"
  }
}

resource "google_logging_metric" "dlq_permanent_failures" {
  name   = "dlq_permanent_failures"
  filter = "resource.type=\"cloud_run_revision\" AND jsonPayload.functionName=\"handle-dlq\" AND severity=\"ERROR\""

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_monitoring_alert_policy" "dlq_permanent_failures_alert" {
  display_name = "DLQ Permanent Failure Detected"
  combiner      = "OR"

  conditions {
    display_name = "A message permanently failed and landed in a DLQ"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND metric.type=\"logging.googleapis.com/user/${google_logging_metric.dlq_permanent_failures.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_COUNT"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.email_alerts.id]
}

resource "google_logging_metric" "finalizer_job_failures" {
  name   = "finalizer_job_failures"
  filter = "resource.type=\"cloud_run_revision\" AND jsonPayload.functionName=\"finalizer\" AND severity=\"ERROR\""

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_monitoring_alert_policy" "finalizer_job_failures_alert" {
  display_name = "Signup Job Finalized as FAILED or PARTIAL_FAILED"
  combiner      = "OR"

  conditions {
    display_name = "Finalizer reported a failed outcome"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND metric.type=\"logging.googleapis.com/user/${google_logging_metric.finalizer_job_failures.name}\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_COUNT"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.email_alerts.id]
}

resource "google_monitoring_alert_policy" "pubsub_backlog_alert" {
  display_name = "Pub/Sub Message Backlog Too Old"
  combiner      = "OR"

  conditions {
    display_name = "Oldest unacked message age exceeds 10 minutes"
    condition_threshold {
      filter          = "resource.type=\"pubsub_subscription\" AND metric.type=\"pubsub.googleapis.com/subscription/oldest_unacked_message_age\""
      comparison      = "COMPARISON_GT"
      threshold_value = 600
      duration        = "60s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_MAX"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.email_alerts.id]
}