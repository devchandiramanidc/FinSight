# FinSight AI — Implementation Plan

## Executive Summary
FinSight AI is a privacy-first personal finance analytics, forecasting, and natural language insights platform built with Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui, Recharts) and FastAPI (Python, SQLAlchemy, Alembic, PostgreSQL/SQLite, scikit-learn, statsmodels). It delivers bank-grade privacy with local CSV imports, deterministic fallbacks, grounded AI assistants, and transparent statistical forecasting.

---

## Architecture Overview

```
+-----------------------------------------------------------------------------------+
|                                  USER BROWSER                                     |
|  Next.js 15+ App Router, React 19, TypeScript Strict, Tailwind CSS, Recharts     |
|  - Dark / Light Mode        - Responsive Layouts (Mobile, Tablet, Desktop)        |
|  - Currency Formatter (INR default ₹)  - Accessible Components & Skeletons        |
+-----------------------------------------------------------------------------------+
                                        |  REST APIs / JSON / JWT
                                        v
+-----------------------------------------------------------------------------------+
|                                FASTAPI BACKEND                                    |
|  - Auth & Security: JWT, Argon2/Bcrypt, Rate Limiting, Ownership Enforcement      |
|  - CSV Engine: Flexible Column Mapping, Deduplication, Sign Normalization        |
|  - Analytics Service: Real-time Metric Aggregations & MoM Calculations            |
|  - ML & Stats Service: Category Classifier, Isolation Forest Anomaly Detection   |
|  - Forecasting Engine: Baseline Naive/Moving Avg + Statsmodels Holt-Winters/ARIMA |
|  - Assistant Service: Grounded Tool Execution + Deterministic Demo Mode           |
+-----------------------------------------------------------------------------------+
                                        |  SQLAlchemy 2.0 ORM
                                        v
+-----------------------------------------------------------------------------------+
|                                DATABASE TIER                                      |
|  - PostgreSQL 16+ (Docker / Production) / SQLite (Zero-dependency local dev/test) |
|  - Alembic Migrations, Decimal-safe Currency Storage, Indexed Foreign Keys        |
+-----------------------------------------------------------------------------------+
```

---

## Detailed Implementation Phases

### Phase 1: Workspace Inspection & Specification Documentation
- [x] Inspect workspace and environment runtimes (Node 22, Python 3.13, Docker).
- [ ] Create `IMPLEMENTATION_PLAN.md`
- [ ] Create `ARCHITECTURE.md`
- [ ] Create `DATA_MODEL.md`
- [ ] Create `TEST_PLAN.md`

### Phase 2: Core Scaffolding, Database, Authentication & Design System
- [ ] Backend structure:
  - `backend/app/core/` (config, security, database, exceptions)
  - `backend/app/models/` (SQLAlchemy models)
  - `backend/app/schemas/` (Pydantic v2 schemas)
  - `backend/app/services/` (auth, transaction, analytics, ml, forecasting, assistant)
  - `backend/app/api/v1/` (routers)
  - Alembic migration setup
- [ ] Frontend structure:
  - Next.js App Router in `frontend/`
  - Tailwind CSS configuration with modern fintech theme (dark/light, slate/indigo/emerald)
  - Component library (`frontend/components/ui/` button, card, input, table, dialog, select, badge, tabs, etc.)
  - Client state & API client (`frontend/lib/api.ts`, auth context)
- [ ] Authentication endpoints & UI:
  - Registration, login, password hashing, JWT bearer tokens, user profile
  - Token refresh / storage with server-side authorization check

### Phase 3: CSV Import, Transaction Management & Dashboard
- [ ] CSV ingestion engine:
  - Automatic & custom column mapping (date, description, amount, debit/credit, category)
  - Date format parsing (ISO, DD/MM/YYYY, MM/DD/YYYY, with ambiguity detection)
  - Amount sign normalization (debit/credit handling, transfer detection)
  - Duplicate transaction detection (content hashing and date-amount matching)
  - Preview before committing, row error reporting, and import batch rollback
- [ ] Transaction management:
  - Full CRUD endpoints, search, multi-field filtering, pagination, sorting
  - Manual category assignment and user-confirmed category flags
- [ ] Analytics & Dashboard:
  - Income, Expense, Net Savings, Savings Rate (₹ INR default)
  - Monthly spending trends, category breakdown, top merchants
  - Recent transactions table, budget utilization widget, recurring payment alerts

### Phase 4: Budgets, Goals, Recurring Detection & Forecasting
- [ ] Budgets:
  - Monthly category-specific budgets, historical comparison, threshold alerts (80%, 100%)
- [ ] Savings Goals:
  - Target amount, target date, monthly contribution calculation, milestone tracking
- [ ] Recurring Transaction Detection:
  - Frequency clustering (weekly, bi-weekly, monthly), confidence scoring, merchant grouping
- [ ] Forecasting & Anomaly Detection:
  - Time series monthly aggregation
  - Chronological train/test validation
  - Baseline Moving Average vs. Holt-Winters / Exponential Smoothing
  - Error metrics: MAE, RMSE, MAPE
  - Isolation Forest & statistical Z-score anomaly detector with explanatory flags

### Phase 5: AI Assistant, Deterministic Demo Mode & Privacy Controls
- [ ] Provider-agnostic LLM interface:
  - Groq / OpenAI / Anthropic / Gemini provider abstraction
  - Tool calling / function calling grounded in user financial records
  - Deterministic assistant fallback when no API key is supplied (pattern-matching queries to real analytics functions)
- [ ] Privacy & Data Management:
  - Full JSON / CSV export of all user transactions, budgets, goals, and insights
  - Account deletion with cascading purge of all records
  - Privacy policy page detailing local processing, zero third-party leakage

### Phase 6: Automated Testing & Verification
- [ ] Backend Pytest suite:
  - Unit tests: CSV parser, date formats, amount normalizer, duplicate detector, metrics, forecasting, anomaly detector
  - Integration tests: Auth, Transaction CRUD, Import flow, Budgets, Goals, Cross-user isolation
- [ ] Frontend Vitest suite:
  - Unit tests for currency formatting, date utilities, form validation schemas, chart transforms
- [ ] Playwright E2E test suite:
  - Full browser verification of registration, login, CSV upload, mapping, dashboard metrics, transaction filtering, budget creation, forecasting, assistant demo, and data export.

### Phase 7: Production Packaging, CI/CD & Documentation
- [ ] Dockerfiles for backend and frontend
- [ ] Docker Compose with PostgreSQL and multi-service setup
- [ ] GitHub Actions CI workflow (lint, typecheck, pytest, vitest, e2e build)
- [ ] Complete README.md, deployment documentation, API reference
- [ ] Real browser run with screenshots and verification artifacts
