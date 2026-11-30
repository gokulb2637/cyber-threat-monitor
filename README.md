# AI-Based Cybersecurity Threat Detection and Log Monitoring Platform

[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/framework-Flask-black.svg)](https://flask.palletsprojects.com/)
[![Scikit-Learn](https://img.shields.io/badge/ML-Isolation%20Forest-orange.svg)](https://scikit-learn.org/)
[![Database](https://img.shields.io/badge/database-SQLite%203-lightgrey.svg)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-32%20passed-success.svg)](https://pytest.org/)

A full-stack, enterprise-grade Security Operations Center (SOC) web application designed for real-time telemetry analysis, rule-based threat detection, machine learning anomaly detection, incident response, and executive compliance reporting.

---

## 1. Project Title
**AI-Based Cybersecurity Threat Detection and Log Monitoring Platform**  
*(Code Name: Aegis SOC)*

---

## 2. Problem Statement
Modern enterprise infrastructures generate gigabytes of disparate server, proxy, authentication, and application log events daily. Manually identifying suspicious access attempts, brute-force password spraying, unauthorized access patterns, and subtle behavioral anomalies is slow, error-prone, and unsustainable for SOC analysts. Organizations require an automated, defensible monitoring platform that rapidly ingests multi-format log records, executes configurable detection heuristics, flags behavioral anomalies via Machine Learning, and manages end-to-end incident response workflows.

---

## 3. Aim
To architect, build, validate, and document a fully operational, production-ready web application that unifies log telemetry parsing, rule-based cybersecurity threat detection, machine learning anomaly prediction, incident triage, and PDF/CSV compliance reporting within an intuitive Security Operations Center interface.

---

## 4. Project Objectives
1. **Multi-Format Log Ingestion:** Support secure upload and normalized parsing of Apache Combined, Nginx, structured CSV, and application syslog files.
2. **Brute Force Detection:** Flag repeated failed login events utilizing configurable sliding time windows.
3. **Threat Intelligence Correlation:** Match incoming telemetry against an administrator-maintained blacklist of suspicious IP indicators.
4. **Behavioral Anomaly Detection:** Implement Scikit-learn Isolation Forest to surface anomalous access vectors without disrupting deterministic rules.
5. **Unified SOC Dashboard:** Provide live interactive metric cards, time-series telemetry charts, and an incident audit feed.
6. **Incident Management & Forensics:** Enable full incident lifecycle tracking (Open, Investigating, Resolved, False Positive) with correlated log inspection and analyst notes.
7. **Compliance Reporting:** Generate daily SOC executive summaries exportable as signed PDF documents and structured CSV files.

---

## 5. Key Features

- **Multi-Format Parsing Engine:** Supports CSV, Apache Common/Combined, Nginx, and comma-delimited logs with fault tolerance and sanitization.
- **Rule-Based Threat Detection:**
  - *Brute Force Detection:* Configurable threshold (default > 5 failed attempts in 60s).
  - *Suspicious IP Blacklist:* Validated IP matching with custom threat reasons.
  - *Excessive Request Rate (DoS/Flood):* Configurable requests/minute limits.
  - *Repeated Unauthorized Access:* Flags repeated HTTP 401/403 and access-denied responses.
  - *Resource Enumeration / Directory Scanning:* Flags probing across many distinct endpoints.
  - *Unusual Access Times:* Off-hours activity detection.
- **Machine Learning Anomaly Detection:** Independent Scikit-learn `IsolationForest` model extracting 8-dimensional activity feature vectors per IP window.
- **Severity Classification & Threat Correlation:** Centralized classification (Critical, High, Medium, Low) with automated multi-vector escalation.
- **Security Alert & Notification System:** Unread alert indicators, top-bar notification badge, and alert management.
- **Incident Response Console:** Full incident drill-down displaying the exact raw/parsed source log lines correlated to the threat window.
- **Executive PDF & CSV Reports:** One-click compliance report generation powered by ReportLab.
- **Defensive Design:** Designed strictly for passive monitoring, telemetry triage, and forensic incident management without offensive network actions.

---

## 6. Technology Stack

### Backend
- **Python:** 3.12 / 3.14
- **Web Framework:** Flask 3.1+
- **Database ORM:** Flask-SQLAlchemy 3.1+
- **Authentication:** Flask-Login 0.6+ & Werkzeug 3.1+
- **Data Analysis:** Pandas & NumPy

### Machine Learning
- **Library:** Scikit-learn 1.4+
- **Algorithm:** Isolation Forest (Unsupervised Anomaly Detection)
- **Serialization:** Joblib

### Frontend
- **Markup & Styling:** HTML5, CSS3, Bootstrap 5.3
- **Icons:** Bootstrap Icons 1.11
- **Visualization:** Chart.js 4.4
- **Design System:** Custom Dark Navy/Charcoal SOC Theme

### Database & Reporting
- **Database:** SQLite 3 (`cybersecurity.db`)
- **PDF Engine:** ReportLab 5.1+

### Quality Assurance & Tooling
- **Testing:** Pytest 8.0+
- **Environment Management:** python-dotenv

---

## 7. System Architecture

```
+-------------------------------------------------------------------------------+
|                            CLIENT BROWSER (SOC UI)                            |
|    Dashboard  |  Log Ingestion  |  Alerts  |  Incidents  |  Reports  |  Rules     |
+---------------------------------------+---------------------------------------+
                                        | HTTP / JSON REST APIs
                                        v
+-------------------------------------------------------------------------------+
|                             FLASK APPLICATION                                 |
|                                                                               |
|  [routes/auth.py]       [routes/dashboard.py]   [routes/logs.py]              |
|  [routes/alerts.py]     [routes/incidents.py]   [routes/ip_management.py]     |
|  [routes/reports.py]    [routes/settings.py]                                  |
+---------------------------------------+---------------------------------------+
                                        |
                  +---------------------+---------------------+
                  v                                           v
+-----------------------------------+     +-----------------------------------+
|      LOG PARSING ENGINE           |     |     THREAT DETECTION ENGINE       |
|  - Apache Combined & Common       |     |  - modules/failed_login.py         |
|  - Nginx Access Format            |     |  - modules/ip_analyzer.py          |
|  - Structured CSV Logs            |     |  - modules/access_analyzer.py      |
|  - Application Syslog Logs        |     |  - modules/severity.py             |
+-----------------+-----------------+     +-----------------+-----------------+
                  |                                         |
                  |                                         v
                  |                       +-----------------------------------+
                  |                       |      MACHINE LEARNING ENGINE      |
                  |                       |  - modules/feature_engineering.py |
                  |                       |  - modules/ml_detector.py         |
                  |                       |  - Scikit-learn IsolationForest   |
                  |                       +-----------------+-----------------+
                  v                                         v
+-------------------------------------------------------------------------------+
|                         DATABASE LAYER (SQLite 3 ORM)                         |
|   users | uploaded_files | logs | incidents | alerts | blocked_ips | rules   |
+-------------------------------------------------------------------------------+
```

---

## 8. End-to-End Data Flow

```
[Operator Login] -> [Flask-Login Session Established]
       |
       v
[Upload Log File] -> [File Validation & Secure Storage (/uploads)]
       |
       v
[Log Parser Engine] -> [Normalized Structured Records (CSV/Apache/Nginx)]
       |
       +------------------------------------+
       |                                    |
       v                                    v
[Rule-Based Heuristic Analyzers]    [Feature Engineering Pipeline]
 - Failed Logins (Brute Force)       - Requests, failures, denied, ratios
 - Suspicious Blacklisted IPs        - Request frequency, unique URIs
 - Excessive Rate & 401/403 Probes          |
       |                                    v
       |                            [Isolation Forest Anomaly Model]
       |                                    |
       +-----------------+------------------+
                         |
                         v
             [Severity Classification Engine]
              (Escalates compound multi-threat vectors)
                         |
                         v
             [Alert Manager & Persistence]
              - Creates Incident records
              - Emits Security Alert
              - Records Audit History
                         |
                         v
             [SOC Live Dashboard & Reports]
              - Real-time Chart.js visual telemetry
              - Filterable Incident drilldown
              - PDF/CSV Compliance Report Export
```

---

## 9. Project Folder Structure

```
cyber-threat-monitor/
|-- app.py                     # Application factory & entrypoint
|-- config.py                  # Environment & directory configuration
|-- conftest.py                # Pytest root path resolution
|-- requirements.txt           # Python dependency specifications
|-- README.md                  # Comprehensive documentation
|-- .gitignore                 # Git ignore rules
|-- .env.example               # Template environment configuration
|-- .env                       # Local active environment configuration
|
|-- database/
|   |-- __init__.py            # Database module export
|   |-- db.py                  # SQLAlchemy db instance
|   |-- models.py              # Schema models: User, Log, Incident, Alert, etc.
|   |-- seed.py                # Database seeder (Admin, default rules, IP blacklist)
|
|-- modules/
|   |-- __init__.py            # Detection engine exports
|   |-- log_parser.py          # Multi-format log parsing & normalization engine
|   |-- failed_login.py        # Sliding-window brute force login detector
|   |-- ip_analyzer.py         # Configurable IP blacklist analyzer & validator
|   |-- access_analyzer.py     # DoS rate, 401/403, and directory enumeration detector
|   |-- feature_engineering.py # 8-dimensional activity feature vector extraction
|   |-- ml_detector.py         # Scikit-learn Isolation Forest model trainer & predictor
|   |-- severity.py            # Centralized severity classification & multi-threat escalation
|   |-- alert_manager.py       # Incident persistence, alert generation & deduplication
|   |-- report_generator.py    # ReportLab PDF & CSV compliance generator
|
|-- routes/
|   |-- __init__.py            # Blueprint registry
|   |-- auth.py                # Authentication (Login, Logout, Session)
|   |-- dashboard.py           # Dashboard routes & telemetry JSON APIs
|   |-- logs.py                # Log upload, parsing & log explorer view
|   |-- incidents.py           # Incident management, details & notes
|   |-- alerts.py              # Security alerts view & mark-read APIs
|   |-- ip_management.py       # Blacklisted IP management
|   |-- reports.py             # PDF/CSV report generation & downloads
|   |-- settings.py            # Detection rules & system settings
|
|-- templates/
|   |-- base.html              # Master SOC dark layout with sidebar & top navbar
|   |-- login.html             # Security login portal
|   |-- dashboard.html         # Main SOC overview dashboard with Chart.js charts
|   |-- upload.html            # Drag-and-drop log upload console
|   |-- logs.html              # Analyzed log telemetry explorer
|   |-- alerts.html            # Security alerts console
|   |-- incidents.html         # Incident management & history
|   |-- incident_detail.html   # Incident forensics & associated source log drill-down
|   |-- ip_management.html     # IP blacklist management
|   |-- reports.html           # Report generation & archive
|   |-- detection_rules.html   # Configurable detection rules & thresholds
|   |-- settings.html          # System settings & ML retrain tool
|   |-- errors/
|       |-- 404.html           # Resource not found page
|       |-- 500.html           # Internal platform error page
|
|-- static/
|   |-- css/
|   |   |-- style.css          # Core dark SOC theme & design system
|   |   |-- dashboard.css      # Dashboard grid, metric cards & feed styling
|   |-- js/
|       |-- main.js            # Sidebar toggle, unread alert poller
|       |-- dashboard.js       # Chart.js live charts & statistics loader
|       |-- upload.js          # Drag-and-drop file uploader & progress bar
|
|-- uploads/                   # Stored uploaded log files (.gitkeep)
|-- reports/                   # Stored generated PDF & CSV reports (.gitkeep)
|-- ml_models/                 # Serialized Isolation Forest joblib model (.gitkeep)
|
|-- sample_logs/               # 5 realistic simulated log datasets (> 500 events)
|   |-- normal_activity.log    # Apache normal browsing logs
|   |-- brute_force_attack.log # Nginx 401 brute force surge
|   |-- suspicious_ip.log      # Blacklisted IP probe logs
|   |-- unusual_access.log     # Excessive rate & resource scanning logs
|   |-- mixed_server_logs.csv  # 300+ events covering all threat categories
|
|-- scripts/
|   |-- init_db.py             # Database creation & seeding script
|   |-- train_model.py         # Isolation Forest baseline training utility
|   |-- generate_sample_logs.py# Generator for 5 simulated log files
|   |-- load_sample_data.py    # Imports sample logs & populates live incidents
|
|-- tests/
    |-- test_auth.py           # Authentication & session tests
    |-- test_parser.py         # Apache, Nginx, CSV & malformed line tests
    |-- test_failed_login.py   # Brute-force detection unit tests
    |-- test_ip_analyzer.py    # IP validation & blacklist matching tests
    |-- test_access_analyzer.py# DoS rate, 401/403 & resource scan tests
    |-- test_ml_detector.py    # ML training, saving, loading & prediction tests
    |-- test_incidents.py      # Incident lifecycle, notes & alert tests
    |-- test_reports.py        # PDF & CSV compliance report generation tests
    |-- test_app.py            # End-to-end endpoints & API smoke tests
```

---

## 10. Database Architecture

The SQLite database (`cybersecurity.db`) contains 9 relational tables:

1. **`users`**:
   - `id` (PK), `username` (Unique, Indexed), `password_hash`, `role`, `created_at`, `is_active`.
2. **`uploaded_files`**:
   - `id` (PK), `filename`, `original_filename`, `file_path`, `uploaded_by`, `file_size`, `upload_time`, `processing_status`, `total_lines`, `parsed_lines`, `invalid_lines`.
   - *Cascade delete:* Removing a file removes all associated logs.
3. **`logs`**:
   - `id` (PK), `uploaded_file_id` (FK), `timestamp` (Indexed), `source_ip` (Indexed), `username` (Indexed), `http_method`, `requested_resource`, `status_code`, `event_type` (Indexed), `event_category`, `user_agent`, `raw_message`, `created_at`.
4. **`incidents`**:
   - `id` (PK), `incident_type` (Indexed), `source_ip` (Indexed), `severity` (Indexed), `detection_method`, `description`, `observed_value`, `threshold_value`, `first_detected`, `last_detected`, `status` (Indexed: Open, Investigating, Resolved, False Positive), `created_at`, `updated_at`.
5. **`alerts`**:
   - `id` (PK), `incident_id` (FK), `title`, `message`, `severity` (Indexed), `detection_method`, `source_ip` (Indexed), `is_read` (Indexed), `created_at`.
6. **`blocked_ips`**:
   - `id` (PK), `ip_address` (Unique, Indexed), `reason`, `added_at`, `added_by`.
7. **`detection_rules`**:
   - `id` (PK), `rule_name` (Unique), `rule_type`, `threshold`, `time_window`, `severity`, `is_enabled`, `description`.
8. **`incident_notes`**:
   - `id` (PK), `incident_id` (FK), `user_id` (FK), `author_username`, `note`, `created_at`.
9. **`audit_logs`**:
   - `id` (PK), `user_id` (FK), `username`, `action`, `entity_type`, `entity_id`, `details`, `timestamp` (Indexed).
10. **`report_history`**:
    - `id` (PK), `report_name`, `report_type`, `file_path`, `start_date`, `end_date`, `total_logs`, `total_incidents`, `generated_by`, `generated_at`.

---

## 11. Detection Algorithms

### 11.1 Brute-Force Authentication Detection
- Groups `LOGIN_FAILED` records by `source_ip`.
- Applies a sliding time window (configurable, default: 60s).
- Evaluates if failed authentication attempts $\ge \text{threshold}$ (default: 5).
- Prevents duplicate alerts for the same continuous attack burst.
- Extracts targeted account usernames for analyst context.

### 11.2 Suspicious IP Blacklist Detection
- Intersects all incoming telemetry with administrator-managed `BlockedIP` indicators.
- Validates IPv4 and IPv6 representations using Python's native `ipaddress` library.
- Flags any request originating from a blacklisted IP address as a **HIGH** severity incident.

### 11.3 Traffic Rate & Pattern Heuristics
- **Excessive Requests (DoS/Flood):** Measures request count within sliding window (default: 100 requests in 60s).
- **Repeated Unauthorized Access:** Aggregates HTTP 401, 403, and `ACCESS_DENIED` events (default: 5 events in 120s).
- **Resource Enumeration (Directory Scan):** Measures unique URI paths accessed by a single IP (default: 20 unique endpoints in 60s).
- **Unusual Access Time:** Identifies requests occurring outside operating hours (default: 08:00 - 18:00 UTC).

### 11.4 Threat Escalation Logic
When an IP triggers multiple concurrent attack vectors within the same monitoring interval (e.g. `BRUTE_FORCE` + `BLACKLISTED_IP` or `EXCESSIVE_REQUESTS` + `REPEATED_ACCESS_DENIED`), the incident is escalated to **CRITICAL**.

---

## 12. Machine Learning Anomaly Detection

- **Algorithm:** Isolation Forest (`sklearn.ensemble.IsolationForest`).
- **Purpose:** Operates independently of rule-based logic to detect multivariate anomalies in behavioral activity distributions.
- **Engineered Feature Vector (8 dimensions):**
  1. `failed_login_count`: Total failed logins in the 5-minute time window.
  2. `success_login_count`: Total successful logins.
  3. `total_request_count`: Total HTTP/application requests.
  4. `access_denied_count`: Total 401/403/Forbidden events.
  5. `distinct_resource_count`: Cardinality of unique URIs accessed.
  6. `request_frequency`: Request rate per active minute.
  7. `failed_login_ratio`: Ratio of failed logins to total authentication events.
  8. `http_error_ratio`: Ratio of $4xx/5xx$ status codes to total requests.
- **Model Training & Persistence:** Trained on a reproducible synthetic baseline (2,500 samples, fixed random seed 42, contamination 0.05) and serialized via `joblib`. The model loads on startup with zero runtime web latency.

---

## 13. Installation Instructions

### Prerequisites
- Python 3.12 or newer installed on your machine.
- Git installed.

### Step 1: Clone or Navigate to the Workspace
```powershell
cd l:\cyber-threat-monitor
```

### Step 2: Create and Activate Virtual Environment
On Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```powershell
pip install -r requirements.txt
```

---

## 14. Environment Setup

Copy the example configuration:
```powershell
Copy-Item .env.example .env
```

The default `.env` configuration:
```ini
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=dev-secret-key-soc-monitor-2026-replace-in-production
DATABASE_URL=sqlite:///cybersecurity.db
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216
ML_MODEL_PATH=ml_models/isolation_forest.joblib
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin
ADMIN_ROLE=Administrator
```

---

## 15. Database Initialization

Run the automated database initialization script:
```powershell
python scripts/init_db.py
```

This creates `cybersecurity.db`, creates all database tables, creates the administrator account, and seeds detection rules and blacklist indicators.

---

## 16. How to Run the Application

### Option A: Load Demonstrative Sample Data (Recommended)
To start with 300+ parsed events, 25 populated incidents, and pre-computed dashboard statistics:
```powershell
python scripts/load_sample_data.py
```

### Option B: Start the Web Server
```powershell
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 17. Demo Administrator Credentials

| Field | Value |
|---|---|
| **Portal URL** | `http://127.0.0.1:5000/login` |
| **Username** | `admin` |
| **Password** | `admin` |
| **Role** | Administrator |

*(Credentials can be changed securely at any time in the Settings console).*

---

## 18. Sample Log Datasets

Five simulated sample log files (> 500 events) are available in `sample_logs/`:

1. **`sample_logs/normal_activity.log`**: 120 lines of normal corporate web traffic (Apache Combined format).
2. **`sample_logs/brute_force_attack.log`**: 25 rapid failed login attempts for administrator accounts from `192.168.1.188` (Nginx format).
3. **`sample_logs/suspicious_ip.log`**: Probing and exploit scanning from blacklisted IPs `198.51.100.45` and `203.0.113.88`.
4. **`sample_logs/unusual_access.log`**: 120 rapid requests and directory scanning from `172.16.50.12`.
5. **`sample_logs/mixed_server_logs.csv`**: 300+ events covering all categories, including normal traffic, failed logins, off-hours access, blacklisted IP events, and ML anomalous vectors.

> **Note:** All sample datasets are synthetic and clearly marked with `# [SIMULATED DATASET]`. No real personal credentials or production IP addresses are used.

---

## 19. Automated Testing Instructions

Execute the complete automated test suite using Pytest:
```powershell
pytest -v
```

### Test Coverage Summary:
- **`tests/test_parser.py`**: Apache, Nginx, CSV, syslog parsing, malformed lines, empty files (7 tests).
- **`tests/test_failed_login.py`**: Sliding window threshold, spaced attempts, below-threshold checks (3 tests).
- **`tests/test_ip_analyzer.py`**: IP address validation, blacklist match, non-match checks (3 tests).
- **`tests/test_access_analyzer.py`**: Excessive request rates, 401/403 surges, distinct resource scans (3 tests).
- **`tests/test_ml_detector.py`**: Synthetic baseline training, Joblib serialization, normal vs anomaly prediction (2 tests).
- **`tests/test_auth.py`**: Login rendering, valid/invalid authentication, route protection, logout (5 tests).
- **`tests/test_incidents.py`**: Incident creation, alert generation, status changes, investigation notes (2 tests).
- **`tests/test_reports.py`**: Metrics calculation, CSV export, PDF compilation with ReportLab (3 tests).
- **`tests/test_app.py`**: Live API endpoints, file uploads, IP management, rule updating (4 tests).

**Result: 32 passed in ~7.5 seconds.**

---

## 20. Screenshots Section

Screenshots should be captured and placed in `docs/screenshots/`:

1. `dashboard_overview.png`: SOC Dashboard showing 6 metric cards, 4 interactive Chart.js charts, and recent incidents table.
2. `log_upload.png`: Drag-and-drop log upload console with progress bar and file metrics table.
3. `log_explorer.png`: Filterable security log explorer with search and category badges.
4. `incident_detail.png`: Incident forensics console with correlated source log lines and analyst notes.
5. `security_alerts.png`: Security alerts console with unread badges and severity filtering.
6. `ip_management.png`: Threat blacklist management interface.
7. `reports_page.png`: Security reports generation and PDF/CSV download archive.

---

## 21. Team Members & Project Roles

| Member Name | Role & Responsibility |
|---|---|
| **Team Member 1** | Project Lead & Full-Stack Flask Architecture |
| **Team Member 2** | Cybersecurity Engineer & Rule-Based Detection Engine |
| **Team Member 3** | Machine Learning Engineer (Isolation Forest & Feature Engineering) |
| **Team Member 4** | UI/UX Designer & Quality Assurance Tester |

---

## 22. Instructions for Each Team Member to Upload to GitHub

Each of the four team members can independently push this complete repository to their personal GitHub accounts.

### Step 1: Create a New GitHub Repository
1. Log into your personal GitHub account: [https://github.com](https://github.com)
2. Click **New Repository** (+ icon at top right).
3. Name the repository: `ai-cyber-threat-monitor`
4. Choose **Public** or **Private**.
5. **Do NOT** check "Add a README", ".gitignore", or "license" (they are already included).
6. Click **Create repository**.
7. Copy your repository's URL (e.g. `https://github.com/<your-username>/ai-cyber-threat-monitor.git`).

### Step 2: Stage, Commit, and Push from Windows PowerShell

Open PowerShell in `l:\cyber-threat-monitor` and execute:

```powershell
# 1. Stage all project files (git automatically respects .gitignore)
git add .

# 2. Commit the complete project
git commit -m "feat: complete implementation of AI cybersecurity threat detection platform"

# 3. Ensure your default branch is main
git branch -M main

# 4. Set the remote to your personal GitHub repository URL
# (Replace <your-username> with your GitHub username)
git remote add origin https://github.com/<your-username>/ai-cyber-threat-monitor.git

# 5. Push to your repository
git push -u origin main
```

*(If you have already configured a different remote, update it using: `git remote set-url origin <new-url>`)*

---

## 23. Future Enhancements

1. **Streaming Telemetry Ingestion:** WebSocket or Kafka streaming ingestion for real-time live syslog feeds.
2. **Automated SOAR Actions:** Webhook-based integration with external firewall APIs (e.g., pfSense, AWS Security Groups).
3. **Deep Learning Classification:** Integration of recurrent neural networks (LSTM/Transformer) for sequence-based anomaly prediction.
4. **MITRE ATT&CK Mapping:** Automatic correlation of incidents to MITRE ATT&CK enterprise tactics and techniques.

---

## License
Confidential Academic & Educational Project. Released under the MIT License.
"# cyber-threat-monitor" 
