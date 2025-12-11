# Report Generation Flow

```
Start
  │
  ├─ Load pre-auth NDJSON (wifi_scan.ndjson)
  │     ├─ Deduplicate BSSIDs
  │     └─ Compute risk, channel, security distributions
  │
  ├─ Load post-auth JSON (post_auth_scan.json) if present
  │     ├─ Connection info
  │     ├─ Devices + open ports
  │     ├─ Vulnerabilities
  │     └─ Recommendations
  │
  ├─ Generate charts (PNG)
  │     ├─ Risk pie
  │     ├─ Channel bar
  │     ├─ Security-type bar
  │     └─ Timeline placeholder
  │
  ├─ Build HTML report
  │     ├─ Executive summary
  │     ├─ Visualizations
  │     ├─ Network tables
  │     ├─ Vulnerabilities & recommendations
  │     └─ Save wifi_security_report.html
  │
  ├─ Build PDF report (if reportlab available)
  │     ├─ Title & executive summary
  │     ├─ Visualizations
  │     ├─ Top networks table
  │     └─ Save wifi_security_report.pdf
  │
  └─ Emit report paths and chart assets in /reports
```
