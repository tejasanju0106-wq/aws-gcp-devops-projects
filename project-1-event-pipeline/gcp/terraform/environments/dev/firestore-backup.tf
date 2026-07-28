resource "google_storage_bucket" "firestore_backups" {
  name     = "devops-learning-p1-teja-firestore-backups"
  location = "US"

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = 30
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_service_account" "firestore_backup" {
  account_id   = "sa-firestore-backup"
  display_name = "Firestore daily backup scheduler"
}

resource "google_project_iam_member" "firestore_backup_export_role" {
  project = var.project_id
  role    = "roles/datastore.importExportAdmin"
  member  = "serviceAccount:${google_service_account.firestore_backup.email}"
}

resource "google_storage_bucket_iam_member" "firestore_backup_bucket_writer" {
  bucket = google_storage_bucket.firestore_backups.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.firestore_backup.email}"
}

resource "google_cloud_scheduler_job" "firestore_daily_backup" {
  name      = "firestore-daily-backup"
  region    = var.region
  schedule  = "0 3 * * *"
  time_zone = "Etc/UTC"

  http_target {
    http_method = "POST"
    uri         = "https://firestore.googleapis.com/v1/projects/${var.project_id}/databases/(default):exportDocuments"
    body = base64encode(jsonencode({
      outputUriPrefix = "gs://${google_storage_bucket.firestore_backups.name}"
    }))
    headers = {
      "Content-Type" = "application/json"
    }
    oauth_token {
      service_account_email = google_service_account.firestore_backup.email
    }
  }
}