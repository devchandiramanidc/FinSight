# FinSight AI — Data Model Specification

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    USERS ||--o{ USER_PREFERENCES : has
    USERS ||--o{ CATEGORIES : owns
    USERS ||--o{ IMPORT_BATCHES : uploads
    USERS ||--o{ TRANSACTIONS : owns
    USERS ||--o{ BUDGETS : sets
    USERS ||--o{ SAVINGS_GOALS : defines
    USERS ||--o{ RECURRING_TRANSACTIONS : tracks
    USERS ||--o{ FORECAST_RUNS : executes
    USERS ||--o{ INSIGHTS : receives
    USERS ||--o{ ASSISTANT_CONVERSATIONS : creates

    IMPORT_BATCHES ||--o{ TRANSACTIONS : contains
    CATEGORIES ||--o{ TRANSACTIONS : classifies
    CATEGORIES ||--o{ BUDGETS : bounds
    ASSISTANT_CONVERSATIONS ||--o{ ASSISTANT_MESSAGES : contains
```

---

## 2. Table Schemas & Definitions

### 2.1 `users`
Primary user identity and credentials.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) / UUID | PRIMARY KEY | Unique user identifier |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL, INDEX | Login email address |
| `hashed_password` | VARCHAR(255) | NOT NULL | Bcrypt/Argon2 password hash |
| `full_name` | VARCHAR(120) | NOT NULL | User's display name |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account active flag |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Registration timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Last update timestamp |

### 2.2 `user_preferences`
User interface and financial localization settings.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Preference record ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, UNIQUE | Owning user |
| `currency_code` | VARCHAR(3) | DEFAULT 'INR' | Default currency (INR, USD, EUR, GBP) |
| `currency_symbol` | VARCHAR(5) | DEFAULT '₹' | Display symbol |
| `date_format` | VARCHAR(20) | DEFAULT 'DD/MM/YYYY' | Presentation date format |
| `theme` | VARCHAR(10) | DEFAULT 'system' | 'light', 'dark', 'system' |
| `anomaly_sensitivity` | VARCHAR(10) | DEFAULT 'medium' | 'low', 'medium', 'high' |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Last update timestamp |

### 2.3 `categories`
Income and expense classification categories (system defaults + custom).
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Category identifier |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, NULLABLE | NULL for system defaults, user_id for custom |
| `name` | VARCHAR(80) | NOT NULL | Category name (e.g. Groceries, Rent) |
| `type` | VARCHAR(20) | NOT NULL | 'expense', 'income', 'transfer' |
| `color` | VARCHAR(20) | NOT NULL | Hex color code for charts |
| `icon` | VARCHAR(40) | NOT NULL | Lucide icon name |
| `is_system` | BOOLEAN | DEFAULT FALSE | True if built-in system category |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |

### 2.4 `import_batches`
Audit log and rollback container for CSV uploads.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Import batch identifier |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Uploader ID |
| `filename` | VARCHAR(255) | NOT NULL | Original CSV filename |
| `row_count` | INTEGER | NOT NULL | Total rows read from file |
| `accepted_count`| INTEGER | NOT NULL | Transactions imported |
| `duplicate_count`| INTEGER | NOT NULL | Skipped duplicates |
| `rejected_count`| INTEGER | NOT NULL | Skipped invalid rows |
| `status` | VARCHAR(20) | DEFAULT 'active' | 'active', 'rolled_back' |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Timestamp of import |

### 2.5 `transactions`
Atomic financial transactions.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Transaction identifier |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `import_batch_id`| VARCHAR(36) | FOREIGN KEY (import_batches.id) ON DELETE SET NULL, INDEX | Origin batch |
| `date` | DATE | NOT NULL, INDEX | Transaction execution date |
| `amount` | NUMERIC(12, 2) | NOT NULL | Absolute monetary value |
| `type` | VARCHAR(10) | NOT NULL | 'debit' (outflow) or 'credit' (inflow) |
| `description` | VARCHAR(255) | NOT NULL, INDEX | Cleaned merchant / description |
| `raw_description`| VARCHAR(500) | NULLABLE | Original unparsed row description |
| `category_id` | VARCHAR(36) | FOREIGN KEY (categories.id) ON DELETE SET NULL, INDEX | Assigned category |
| `category_confirmed`| BOOLEAN | DEFAULT FALSE | True if user manually approved |
| `is_recurring` | BOOLEAN | DEFAULT FALSE | True if flagged as recurring |
| `account_name` | VARCHAR(100) | DEFAULT 'Default Account' | Bank / Card account name |
| `notes` | TEXT | NULLABLE | Optional user notes |
| `content_hash` | VARCHAR(64) | NOT NULL, INDEX | SHA256(date + amount + type + desc) for deduplication |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Last update timestamp |

### 2.6 `budgets`
Monthly spending targets per category.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Budget ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `category_id` | VARCHAR(36) | FOREIGN KEY (categories.id) ON DELETE CASCADE | Target category |
| `period_month` | INTEGER | NOT NULL | Month (1-12) |
| `period_year` | INTEGER | NOT NULL | Year (e.g. 2026) |
| `amount_limit` | NUMERIC(12, 2) | NOT NULL | Limit in user's currency |
| `alert_threshold_pct`| INTEGER | DEFAULT 80 | Percentage (e.g. 80%) to warn user |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |

### 2.7 `savings_goals`
Milestone savings targets with timeline projections.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Goal ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `name` | VARCHAR(100) | NOT NULL | Goal title (e.g. Emergency Fund) |
| `target_amount` | NUMERIC(12, 2) | NOT NULL | Desired savings target |
| `current_amount`| NUMERIC(12, 2) | DEFAULT 0.00 | Currently allocated savings |
| `target_date` | DATE | NOT NULL | Goal target achievement date |
| `monthly_contribution` | NUMERIC(12, 2) | DEFAULT 0.00 | Planned monthly savings rate |
| `category_id` | VARCHAR(36) | FOREIGN KEY (categories.id) ON DELETE SET NULL | Optional related category |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Last update timestamp |

### 2.8 `recurring_transactions`
Identified subscription and bill patterns.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Recurring item ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `merchant_name` | VARCHAR(120) | NOT NULL | Identified merchant or service |
| `typical_amount`| NUMERIC(12, 2) | NOT NULL | Average periodic cost |
| `frequency` | VARCHAR(20) | NOT NULL | 'weekly', 'biweekly', 'monthly', 'yearly' |
| `last_date` | DATE | NOT NULL | Most recent transaction date |
| `confidence_score`| NUMERIC(4, 3) | NOT NULL | Detection confidence (0.000 to 1.000) |
| `status` | VARCHAR(20) | DEFAULT 'detected' | 'detected', 'confirmed', 'dismissed' |
| `category_id` | VARCHAR(36) | FOREIGN KEY (categories.id) ON DELETE SET NULL | Associated category |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Creation timestamp |

### 2.9 `forecast_runs`
Stored time-series evaluations and future projections.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Forecast record ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `horizon_months`| INTEGER | NOT NULL | Forecast length (1, 2, 3 months) |
| `model_type` | VARCHAR(50) | NOT NULL | 'moving_average', 'holt_winters', 'linear_trend' |
| `historical_months` | INTEGER | NOT NULL | Historical periods utilized |
| `error_mae` | NUMERIC(12, 2) | NULLABLE | Mean Absolute Error on test window |
| `error_rmse` | NUMERIC(12, 2) | NULLABLE | Root Mean Squared Error on test window |
| `error_mape` | NUMERIC(6, 2) | NULLABLE | Mean Absolute Percentage Error (%) |
| `forecast_data` | JSONB / TEXT | NOT NULL | Projected values, dates, confidence bands |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Generation timestamp |

### 2.10 `insights`
Automated financial health notifications.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Insight ID |
| `user_id` | VARCHAR(36) | FOREIGN KEY (users.id) ON DELETE CASCADE, INDEX | Owning user |
| `type` | VARCHAR(40) | NOT NULL | 'spending_spike', 'budget_risk', 'recurring_change', 'anomaly' |
| `title` | VARCHAR(150) | NOT NULL | Short headline |
| `message` | TEXT | NOT NULL | Grounded explanation with numbers |
| `severity` | VARCHAR(20) | DEFAULT 'info' | 'info', 'warning', 'critical' |
| `source_data` | JSONB / TEXT | NULLABLE | Contextual metrics triggering insight |
| `is_dismissed` | BOOLEAN | DEFAULT FALSE | Dismissal flag |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Generation timestamp |

### 2.11 `assistant_conversations` & `assistant_messages`
Conversational assistant history with tool grounding.
| Field | Type | Modifiers | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | PRIMARY KEY | Message/Conversation ID |
| `user_id` / `conv_id` | VARCHAR(36) | FOREIGN KEY, INDEX | User or Conversation relation |
| `role` | VARCHAR(20) | NOT NULL | 'user', 'assistant' |
| `content` | TEXT | NOT NULL | Message text |
| `tool_calls` | JSONB / TEXT | NULLABLE | Analytics functions invoked |
| `metrics_grounding`| JSONB / TEXT | NULLABLE | Exact data points cited |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | Message timestamp |
