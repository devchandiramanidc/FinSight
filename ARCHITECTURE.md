# FinSight AI — Architecture Specification

## 1. System Architecture

FinSight AI is built as a modular multi-tier application designed for security, developer experience, and privacy-first financial computation.

```
                    +------------------------------------+
                    |        Client Layer (Web UI)       |
                    |   Next.js 15 (React 19, TS strict) |
                    |   Tailwind CSS + shadcn/ui         |
                    |   Recharts + Lucide Icons          |
                    +-----------------+------------------+
                                      |
                           HTTPS / JSON REST API
                           Authorization: Bearer <JWT>
                                      |
                    +-----------------v------------------+
                    |        API Gateway / Routing       |
                    |        FastAPI + CORS + Auth       |
                    +-----------------+------------------+
                                      |
       +------------------------------+------------------------------+
       |                              |                              |
+------v------+               +-------v------+               +-------v-------+
| Core Auth & |               | Ingestion &  |               | ML, Forecast  |
| User Domain |               | Transactions |               | & AI Engine   |
| - Users     |               | - CSV Parser |               | - Anomaly Det |
| - Settings  |               | - Mapper     |               | - Forecast TS |
| - Security  |               | - Aggregates |               | - LLM Router  |
+------+------+               +-------+------+               +-------+-------+
       |                              |                              |
       +------------------------------+------------------------------+
                                      |
                    +-----------------v------------------+
                    |       Data Persistence Layer       |
                    |     SQLAlchemy 2.0 ORM + Alembic   |
                    |  PostgreSQL 16 (or SQLite Local)   |
                    +------------------------------------+
```

---

## 2. Frontend Architecture

### 2.1 Framework & Core Libraries
- **Framework**: Next.js App Router (15.x), React 19, TypeScript in `strict: true` mode.
- **Styling**: Tailwind CSS with CSS variables for seamless Dark and Light themes.
- **Component Primitives**: Accessible Radix UI primitives / shadcn-compatible styling.
- **Charts**: Recharts with customized responsive containers, tooltips, and INR currency formatting (`₹`).
- **Form Management**: `react-hook-form` paired with `zod` for type-safe client-side validation.
- **Icons**: `lucide-react`.

### 2.2 Client Routing Architecture
- `/(auth)/login` & `/(auth)/register`: Public authentication views.
- `/(marketing)/` & `/(marketing)/privacy`: Landing page and privacy manifesto.
- `/(app)/dashboard`: Executive personal finance summary.
- `/(app)/transactions`: Transaction search, filtering, inline editing, and category reassignment.
- `/(app)/transactions/import`: 4-step CSV upload, column mapping, row validation preview, and commit.
- `/(app)/analytics`: Spending breakdowns, merchant frequency, MoM comparisons.
- `/(app)/budgets`: Monthly budget limits, progress gauges, and threshold breach warnings.
- `/(app)/goals`: Savings goals, milestone tracking, and monthly contribution projections.
- `/(app)/recurring`: Recurring subscription / bill detection with user confirmation.
- `/(app)/forecast`: Expense time-series projections with confidence bands and model metrics.
- `/(app)/insights`: Rule-based and model-generated financial alerts and savings opportunities.
- `/(app)/assistant`: Interactive financial chat with grounded data citations.
- `/(app)/settings`: Preferences (currency, theme), export (JSON/CSV), and account deletion.

---

## 3. Backend Architecture

### 3.1 Framework & Concurrency
- **FastAPI**: Async HTTP framework with automatic OpenAPI 3.1 documentation generation.
- **Pydantic v2**: High-performance request payload parsing, sanitization, and response serialization.
- **SQLAlchemy 2.0**: Typed ORM with explicit session lifecycle, parameterized queries, and dual engine support (`postgresql+psycopg` and `sqlite+aiosqlite` / `sqlite`).

### 3.2 Service Layer Breakdown
1. **AuthService**: Password hashing with bcrypt, JWT token generation, expiration enforcement, and user isolation verification.
2. **ImportService**: CSV dialect detection, flexible column header resolution, date format parsing, amount sign normalization (debit/credit), duplicate hashing, and batch rollback capabilities.
3. **TransactionService**: Paginated queries, multi-criteria filtering (date range, category, merchant, amount, type), update hooks, and recalculation triggers.
4. **AnalyticsService**: High-speed aggregation for monthly totals, savings rates, category ratios, merchant distributions, and MoM trends.
5. **CategorizationService**: Dual-tier category engine (Rule-based Regex matcher + scikit-learn Naive Bayes / SGD text classifier with confidence scoring).
6. **AnomalyService**: Isolation Forest & rolling Z-score outlier detection identifying unusual expense spikes, unexpected merchant charges, and duplicate anomalies.
7. **ForecastingService**: Chronological time-series forecasting comparing Naive Seasonal / Rolling Moving Average with statsmodels Holt-Winters Exponential Smoothing. Calculates real test-split error metrics (MAE, RMSE, MAPE).
8. **AssistantService**: Grounded Natural Language Financial Assistant. Maps user queries to authorized internal analytics tools; executes deterministic calculations; provides clear citations and fallback demo mode.

---

## 4. Security & Privacy Model

1. **Zero External Leakage**: No financial transaction data is sent to external cloud APIs by default.
2. **Provider-Agnostic LLM Isolation**: When AI features are activated, only high-level aggregated statistics or anonymized figures are passed to the model—never raw account numbers, personal identifiers, or unvetted queries.
3. **Strict User Isolation**: Every database query is strictly filtered by `user_id` derived from the validated JWT token. Cross-tenant access is structurally prevented at the repository layer.
4. **Data Ownership & Portability**: Users can export their entire database history in standard JSON or CSV at any time, and trigger permanent hard deletion of all user records.
5. **Input Sanitization & Injection Defense**: Parameterized SQL queries via SQLAlchemy prevent SQL injection. Uploaded CSVs are parsed strictly as plain tabular text with size limits and MIME validation.
