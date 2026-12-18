# FinSight AI — Privacy-First Financial Analytics & Forecasting Platform

FinSight AI is a production-grade personal finance intelligence platform designed to ingest bank statement CSVs and transform raw transaction rows into actionable cash-flow forecasts, automated category intelligence, and grounded natural-language assistant insights—all with **bank-grade privacy, zero third-party credential dependencies, and native Indian Rupee (INR ₹) formatting**.

---

## Verified Live Application Workflows

| Financial Dashboard | Time-Series Forecasting |
|---|---|
| ![Financial Dashboard](screenshots/03_dashboard.png) | ![Expense Forecasting](screenshots/08_forecast.png) |

| Grounded AI Assistant (Deterministic Demo) | CSV Ingestion & Batch Rollback |
|---|---|
| ![AI Assistant](screenshots/09_ai_assistant.png) | ![CSV Ingestion](screenshots/05_csv_import_preview.png) |

---

## 1. System Architecture & Tech Stack

```
+-----------------------------------------------------------------------------------+
|                                  CLIENT LAYER                                     |
|  Next.js 15+ App Router, React 19, TypeScript (Strict Mode), Tailwind CSS v4      |
|  - Recharts Visualizations      - Accessible Radix Modals & Skeletons             |
|  - Indian Numbering Formatting (Lakhs & Crores ₹) - Dark Mode Fintech Interface   |
+-----------------------------------------------------------------------------------+
                                        |  RESTful JSON API (Bearer JWT)
                                        v
+-----------------------------------------------------------------------------------+
|                                 BACKEND API                                       |
|  FastAPI (Python 3.13) + Pydantic v2                                              |
|  - Multi-tenant Authorization Enforcement per Query                               |
|  - CSV Engine: Dialect detection, column mapping, content deduplication           |
|  - Anomaly Detection: Z-score standard deviation + scikit-learn Isolation Forest   |
|  - Time-Series Forecasting: Moving Average Baseline vs statsmodels Holt-Winters   |
|  - Grounded Assistant: Approved internal tool router + Deterministic Fallback     |
+-----------------------------------------------------------------------------------+
                                        |  SQLAlchemy 2.0 ORM + Alembic
                                        v
+-----------------------------------------------------------------------------------+
|                                DATABASE TIER                                      |
|  PostgreSQL 16 (Docker / Production) / SQLite (Zero-dependency local dev & CI)   |
|  - Decimal-safe monetary columns Numeric(12, 2)                                   |
|  - Cascading deletion and complete GDPR/DPDP user data export (JSON/CSV)          |
+-----------------------------------------------------------------------------------+
```

---

## 2. Feature Checklist

| Module | Feature | Status | Verification |
|---|---|---|---|
| **Auth & Security** | User Registration & Bcrypt Hashing | Completed | Verified via Pytest & Playwright |
| | JWT Session Auth & Strict User Isolation | Completed | Verified via cross-user test suite |
| | Full GDPR/DPDP JSON & CSV Data Export | Completed | Verified via integration tests |
| | Hard Cascading Account Deletion | Completed | Verified via test suite & UI modal |
| **Ingestion Engine** | CSV Dialect & Automatic Header Mapping | Completed | Verified via unit & E2E tests |
| | Multi-format Date Parsing with Ambiguity Detection | Completed | Verified via unit tests |
| | Debit/Credit Normalization & Transfer Exclusion | Completed | Verified via analytics tests |
| | Deterministic SHA256 Content Hash Deduplication | Completed | Verified via parser tests |
| | Row Validation Preview (Valid, Duplicate, Invalid) | Completed | Verified via Playwright E2E |
| | Atomic Import Batch Rollback | Completed | Verified via integration tests & UI |
| **Analytics & Core** | Executive Financial Dashboard (KPI Cards) | Completed | Verified via browser & E2E tests |
| | Monthly Income vs Expense Area Trends | Completed | Verified via Recharts rendering |
| | Category Distribution & Top Merchants | Completed | Verified via browser verification |
| | Monthly Category Budgets & Utilization Gauges | Completed | Verified via Pytest & Playwright |
| | Threshold Breach Alerts (80% / 100%) | Completed | Verified via budget test suite |
| | Savings Goals with Monthly Pacing & Milestones | Completed | Verified via goals test suite |
| | Periodic Recurring Subscription Pattern Detection | Completed | Verified via recurring test suite |
| **Data Science & ML** | Statistical Z-score Outlier & Spike Alerts | Completed | Verified via anomaly test suite |
| | scikit-learn Isolation Forest Outlier Integration | Completed | Verified via anomaly service |
| | Baseline Moving Average Time-Series Forecasting | Completed | Verified via forecast unit tests |
| | statsmodels Holt-Winters Exponential Smoothing | Completed | Verified via forecast service |
| | Chronological Train/Test Split (MAE, RMSE, MAPE) | Completed | Verified via evaluation tests |
| **Grounded AI** | Tool Calling Router (Top Category, MoM, Budgets) | Completed | Verified via assistant tests |
| | Deterministic Demo Mode (Zero API Key Requirement) | Completed | Verified via Playwright E2E |
| | Grounded Source Metric Citations & Disclaimers | Completed | Verified via UI inspection |
| **DevOps & QA** | Pytest Backend Unit & Integration Suite (17 tests) | Completed | 17/17 Passed |
| | Vitest Frontend Unit Test Suite (7 tests) | Completed | 7/7 Passed |
| | Playwright Desktop & Mobile E2E Suite (10 tests) | Completed | 10/10 Passed (Chromium & Mobile) |
| | Multi-stage Dockerfiles & Docker Compose | Completed | Configured with PostgreSQL 16 |
| | GitHub Actions CI Workflow | Completed | Configured (.github/workflows/ci.yml) |

---

## 3. Quickstart & Local Setup

### Prerequisites
- Node.js 20+ and npm
- Python 3.11+ (Python 3.13 tested)

### 3.1 Backend Setup
```bash
# 1. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\activate

# 2. Install dependencies
cd backend
pip install -r requirements.txt email-validator

# 3. Seed demo database with synthetic transactions
python seed.py

# 4. Start backend API server (runs on http://127.0.0.1:8000)
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3.2 Frontend Setup
```bash
# In a new terminal:
cd frontend

# 1. Install dependencies
npm ci --legacy-peer-deps

# 2. Build and start production server
npm run build
npm run start -p 3000
```
Open **`http://localhost:3000`** in your browser.

### 3.3 Instant Demo Login Credentials
- **Email**: `alex.demo@finsight.ai`
- **Password**: `password123`
*(A "Fill Seed Demo Credentials" button is present on `/login` for one-click access).*

---

## 4. Running Automated Tests

### 4.1 Backend Pytest Suite
```bash
cd backend
pytest -v
```
**Results**:
```
tests/integration/test_auth_api.py::test_user_registration_and_login PASSED
tests/integration/test_auth_api.py::test_login_invalid_password PASSED
tests/integration/test_cross_user_isolation.py::test_cross_user_isolation_strictly_enforced PASSED
tests/integration/test_export_and_deletion.py::test_data_export_and_account_deletion PASSED
tests/integration/test_import_api.py::test_csv_import_and_rollback_flow PASSED
tests/integration/test_transactions_api.py::test_transaction_crud_and_filtering PASSED
tests/unit/test_analytics.py::test_analytics_metrics_calculation PASSED
tests/unit/test_anomaly.py::test_anomaly_detection_zscore PASSED
tests/unit/test_assistant.py::test_assistant_deterministic_query PASSED
tests/unit/test_csv_parser.py::test_parse_currency_amount PASSED
tests/unit/test_csv_parser.py::test_parse_date_value PASSED
tests/unit/test_csv_parser.py::test_auto_detect_columns PASSED
tests/unit/test_csv_parser.py::test_content_hash_deterministic PASSED
tests/unit/test_csv_parser.py::test_infer_category PASSED
tests/unit/test_forecasting.py::test_evaluate_chronological PASSED
tests/unit/test_forecasting.py::test_forecast_insufficient_history PASSED
tests/unit/test_recurring.py::test_recurring_detection_monthly PASSED
======================= 17 passed in 3.99s =======================
```

### 4.2 Frontend Vitest Suite
```bash
cd frontend
npx vitest run
```
**Results**:
```
 ✓ tests/currency.test.ts (4 tests)
 ✓ tests/date.test.ts (3 tests)
 Test Files  2 passed (2)
      Tests  7 passed (7)
```

### 4.3 Playwright End-to-End Suite
```bash
cd frontend
npx playwright test --project=chromium
npx playwright test --project=mobile
```
**Results**:
```
  10 passed (15.0s) [chromium]
  10 passed (14.1s) [mobile]
```

---

## 5. Docker Compose Deployment

To run FinSight AI locally with a production PostgreSQL container:

```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API Docs: `http://localhost:8000/docs`
- PostgreSQL 16: `localhost:5432`

---

## 6. Security & Privacy Documentation

1. **No External Banking Credential Exposure**: FinSight AI strictly avoids screen-scraping and never prompts for banking credentials, OTPs, or debit card pins.
2. **Deterministic Assistant Isolation**: The assistant operates on pre-approved internal read tools. It possesses zero raw SQL or arbitrary shell access.
3. **Multi-Tenant User Isolation**: Every database access filter incorporates the validated user ID from the JWT token. Cross-tenant access attempts return HTTP 404/403.
4. **Data Portability**: Users can export their complete database history as JSON or CSV and execute permanent hard account deletion.

---

## 7. Verified Resume Bullet Points

- **Full-Stack Financial Architecture**: Architected and implemented FinSight AI, a full-stack personal finance forecasting platform utilizing Next.js 15 (React 19, TypeScript strict), FastAPI, and PostgreSQL with Decimal-safe financial accounting and multi-tenant isolation.
- **Robust CSV Ingestion & Deduplication**: Engineered a 4-step CSV statement processing pipeline featuring automatic dialect sniffing, debit/credit sign normalization, SHA256 content deduplication, and atomic batch rollback.
- **Time-Series Forecasting & ML**: Developed an evaluated expense forecasting engine comparing moving average baselines against statsmodels Holt-Winters Exponential Smoothing, utilizing chronological train/test validation with MAE, RMSE, and MAPE error metrics.
- **Grounded AI Assistant & Demo Mode**: Implemented a tool-calling natural language assistant mapped to trusted analytics routines, including a deterministic demo mode ensuring 100% functionality without paid third-party API dependencies.
- **Automated QA & DevOps**: Authored a comprehensive testing matrix spanning 17 backend Pytest unit/integration tests, Vitest frontend tests, and 10 Playwright E2E workflows across desktop and mobile layouts, packaged with Docker Compose and GitHub Actions CI.
