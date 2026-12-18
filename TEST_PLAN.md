# FinSight AI — Automated Testing Plan

## 1. Testing Philosophy & Standards

FinSight AI employs a multi-layered verification strategy:
- **No Mocking of Core Logic**: Financial math, date handling, CSV parsing, deduplication, and authorization checks are tested with real calculations and genuine database operations.
- **Privacy & Fixture Safety**: Only synthetic financial data is used in test fixtures.
- **Fail-Fast & Zero-Flake**: Tests run in deterministic sandboxes with clean database resets per suite.

---

## 2. Test Suites & Coverage Breakdown

### 2.1 Backend Unit Tests (`backend/tests/unit/`)
1. **`test_csv_parser.py`**:
   - Standard comma, semicolon, tab delimited files.
   - Ambiguous date detection (e.g. `04/05/2026` vs explicit ISO `2026-05-04`).
   - Debit / credit column extraction without double-counting.
   - Negative amount handling and refund normalization.
   - Malformed line detection, empty values, non-numeric amounts.
2. **`test_deduplication.py`**:
   - Content hash determinism across identical records.
   - Collision safety across distinct accounts or dates.
3. **`test_categorization.py`**:
   - Keyword and regex rule matcher accuracy.
   - ML classifier inference, confidence thresholding, and 'Uncategorized' fallback.
4. **`test_analytics.py`**:
   - Net cash flow = Total Income - Total Expenses.
   - Savings rate formula: `(Income - Expense) / Income * 100` (safe handling for 0 income).
   - Month-over-month percentage change calculation.
   - Transfer exclusion from expense / income totals.
5. **`test_recurring.py`**:
   - Weekly, bi-weekly, monthly intervals clustering.
   - Standard deviation tolerances on amounts and dates.
6. **`test_forecasting.py`**:
   - Chronological train/test split (no lookahead leakage).
   - Baseline Moving Average vs Holt-Winters.
   - MAE, RMSE, MAPE accuracy metric computation.
   - Graceful fallback when fewer than 3 historical periods exist.
7. **`test_anomaly_detection.py`**:
   - Z-score statistical baseline flags outliers.
   - Isolation Forest integration on transaction features.
8. **`test_assistant.py`**:
   - Tool calling router: question intent to function mapping.
   - Deterministic demo mode responses strictly grounded in analytics outputs.

### 2.2 Backend Integration Tests (`backend/tests/integration/`)
1. **`test_auth_api.py`**:
   - User registration with duplicate email rejection.
   - Login with valid credentials (JWT generation) and invalid password (401).
   - Protected endpoint token verification.
2. **`test_transactions_api.py`**:
   - Transaction CRUD (Create, Read, Update, Delete).
   - Multi-criteria filtering (date range, type, category, search).
   - Pagination offsets and limit enforcement.
3. **`test_import_api.py`**:
   - CSV upload -> column mapping preview -> commit workflow.
   - Batch summary report (accepted, rejected, duplicates).
   - Batch rollback (atomically removes all transactions from the batch).
4. **`test_budgets_and_goals_api.py`**:
   - Budget creation, actual spend aggregation, threshold alert triggers.
   - Savings goal progress calculation and monthly target pacing.
5. **`test_cross_user_isolation.py`**:
   - User B attempts to GET/UPDATE/DELETE User A's transaction, budget, goal, or import batch -> strictly returns 404 or 403.
6. **`test_export_and_deletion.py`**:
   - Export full user data package in JSON and CSV formats.
   - Hard account deletion cascades and completely removes all transactions, batches, and preferences.

### 2.3 Frontend Tests (`frontend/tests/`)
1. **`currency.test.ts`**:
   - INR formatting: `₹1,50,000.00`, negative values `-₹2,500.00`.
   - Locale currency formatting fallbacks (USD, EUR).
2. **`date.test.ts`**:
   - Date presentation formatting, relative dates, and month keys (`YYYY-MM`).
3. **`validators.test.ts`**:
   - Zod schema validation for transaction creation, budgets, and goals.
4. **`chart_transforms.test.ts`**:
   - Time-series monthly chart aggregation transformations for Recharts.

### 2.4 Playwright End-to-End Tests (`frontend/e2e/`)
1. **User Journey**:
   - User registers a new test account.
   - Logs in and arrives at empty-state dashboard.
   - Navigates to `/transactions/import` and uploads synthetic CSV (`synthetic_statement.csv`).
   - Verifies column mapping preview and confirms import.
   - Returns to `/dashboard`: verifies KPI cards (Income, Expense, Cash Flow, Savings Rate) reflect actual data.
   - Navigates to `/transactions`: filters by category, searches by merchant, edits a transaction, deletes a transaction.
   - Navigates to `/budgets`: creates a category budget and checks visual progress bar.
   - Navigates to `/goals`: creates a savings goal with target date.
   - Navigates to `/forecast`: views 3-month expense projection and model evaluation metrics.
   - Navigates to `/assistant`: submits queries in deterministic demo mode ("Where did I spend the most?", "Compare my spending with last month") and verifies grounded responses.
   - Navigates to `/settings`: exports data package, verifies download, triggers account deletion.
   - Verifies redirection to login and inability to sign in with deleted account.
2. **Responsive Verification**:
   - Tests viewport widths: Desktop (1280px), Tablet (768px), and Mobile (375px).
   - Tests dark / light mode toggle.
