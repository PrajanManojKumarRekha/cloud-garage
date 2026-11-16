global:
  scrape_interval: 30s
  scrape_timeout: 25s
  external_labels:
    environment: cloud-dev
    cluster: garage-cloud-dev-cae

scrape_configs:
  - job_name: project-service
    metrics_path: /actuator/prometheus
    scheme: http
    honor_timestamps: true
    static_configs:
      - targets: ["project-service:8080"]
    metric_relabel_configs:
      - source_labels: [__name__]
        regex: garage_project_context_.*
        action: keep

remote_write:
  - url: "${remote_write_url}"
    azuread:
      cloud: AzurePublic
      managed_identity:
        client_id: "${scraper_client_id}"