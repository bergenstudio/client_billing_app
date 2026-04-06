# Local Estimates Reconciliation App

## Goal
A small app that runs locally on one machine and helps track:
- client/project estimates
- actual purchases
- differences between estimate and actual
- summary reporting by client, project, category, vendor, and status

## Recommended stack
- **Python**
- **Streamlit** for the UI
- **SQLite** for local storage
- **Pandas** for imports/exports and reporting

Why this stack:
- very fast to build
- local-first
- no backend or hosting
- easy CSV import/export
- SQLite is enough for a single-user app

---

## Core product decisions

### 1) Keep matching mostly manual
Do not start with fuzzy matching. Every actual purchase row should have an optional link to an estimate line item. The user can choose the match from a dropdown.

This avoids a lot of false matches and edge-case pain.

### 2) Store estimates and actuals separately
Do not overwrite estimate rows with actuals. Keep them as separate records and derive the comparison.

### 3) Derive status instead of hand-entering it
Comparison status should be computed from the relationship between estimate rows and actual rows.

Primary statuses:
- `price_same`
- `price_different`
- `did_not_buy`
- `unexpected_purchase`

Optional later statuses:
- `quantity_different`
- `substituted_item`
- `partially_purchased`

### 4) Use stable IDs everywhere
Every project, estimate row, and actual row gets an ID.

For imports, support a user-visible `line_code` field so she can preserve a stable line item reference across revisions.

---

## Data model

## Table: clients
Represents the customer.

Fields:
- `id` INTEGER PRIMARY KEY
- `name` TEXT NOT NULL
- `email` TEXT NULL
- `phone` TEXT NULL
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

## Table: projects
A client can have multiple projects.

Fields:
- `id` INTEGER PRIMARY KEY
- `client_id` INTEGER NOT NULL
- `name` TEXT NOT NULL
- `location` TEXT NULL
- `status` TEXT NOT NULL DEFAULT 'active'
- `start_date` TEXT NULL
- `end_date` TEXT NULL
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

Foreign keys:
- `client_id` -> `clients.id`

## Table: estimate_items
The original estimated line items.

Fields:
- `id` INTEGER PRIMARY KEY
- `project_id` INTEGER NOT NULL
- `line_code` TEXT NULL
- `room` TEXT NULL
- `category` TEXT NULL
- `vendor` TEXT NULL
- `description` TEXT NOT NULL
- `sku` TEXT NULL
- `quantity_est` REAL NOT NULL DEFAULT 1
- `unit_price_est` REAL NOT NULL DEFAULT 0
- `shipping_est` REAL NOT NULL DEFAULT 0
- `tax_est` REAL NOT NULL DEFAULT 0
- `other_est` REAL NOT NULL DEFAULT 0
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

Derived in queries/UI:
- `line_total_est = quantity_est * unit_price_est + shipping_est + tax_est + other_est`

Foreign keys:
- `project_id` -> `projects.id`

## Table: actual_items
Actual purchased line items.

Fields:
- `id` INTEGER PRIMARY KEY
- `project_id` INTEGER NOT NULL
- `matched_estimate_item_id` INTEGER NULL
- `purchase_date` TEXT NULL
- `room` TEXT NULL
- `category` TEXT NULL
- `vendor` TEXT NULL
- `description` TEXT NOT NULL
- `sku` TEXT NULL
- `quantity_actual` REAL NOT NULL DEFAULT 1
- `unit_price_actual` REAL NOT NULL DEFAULT 0
- `shipping_actual` REAL NOT NULL DEFAULT 0
- `tax_actual` REAL NOT NULL DEFAULT 0
- `other_actual` REAL NOT NULL DEFAULT 0
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

Derived in queries/UI:
- `line_total_actual = quantity_actual * unit_price_actual + shipping_actual + tax_actual + other_actual`

Foreign keys:
- `project_id` -> `projects.id`
- `matched_estimate_item_id` -> `estimate_items.id`

## Table: project_files (optional, later)
If she wants to attach PDFs, screenshots, or quotes.

Fields:
- `id` INTEGER PRIMARY KEY
- `project_id` INTEGER NOT NULL
- `file_name` TEXT NOT NULL
- `file_path` TEXT NOT NULL
- `file_type` TEXT NULL
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL

---

## Reconciliation logic

### For each estimate item
1. Find linked actual item(s).
2. If none exist -> `did_not_buy`
3. If linked actual exists:
   - compare total price and quantity
   - if same quantity and same total -> `price_same`
   - if linked but total differs -> `price_different`
   - optionally if quantity differs -> `quantity_different`

### For each actual item
1. If `matched_estimate_item_id` is null -> `unexpected_purchase`
2. Otherwise it is part of a matched estimate comparison

### Price comparison rule
For v1, compare **line total**, not just unit price.
That is simpler and captures shipping/tax differences.

Useful derived fields:
- `estimate_total`
- `actual_total`
- `difference_amount = actual_total - estimate_total`
- `difference_pct = (actual_total - estimate_total) / estimate_total`

Handle divide-by-zero safely if estimate total is zero.

---

## Main screens

## 1. Projects
Purpose: create/select client projects.

Features:
- client list
- project list
- create new client
- create new project
- filter by active/completed
- quick stats per project:
  - estimated total
  - actual total
  - variance
  - unmatched actual count
  - unpurchased estimate count

## 2. Estimate Items
Purpose: manage the original quote/estimate.

Features:
- editable table
- add/edit/delete rows
- CSV import
- export estimate CSV
- filters by room, category, vendor
- columns shown:
  - line_code
  - room
  - category
  - vendor
  - description
  - quantity_est
  - unit_price_est
  - shipping_est
  - tax_est
  - other_est
  - line_total_est

Nice-to-have:
- duplicate selected row
- bulk category/room edits

## 3. Actual Purchases
Purpose: record what was actually purchased.

Features:
- editable table
- add/edit/delete rows
- CSV import
- export actuals CSV
- manual match dropdown to estimate item
- filters by room, category, vendor, matched/unmatched
- columns shown:
  - purchase_date
  - room
  - category
  - vendor
  - description
  - quantity_actual
  - unit_price_actual
  - shipping_actual
  - tax_actual
  - other_actual
  - line_total_actual
  - matched_estimate_item_id / line_code

Nice-to-have:
- show likely matches based on exact description/vendor

## 4. Reconciliation
Purpose: compare estimates vs actuals.

Views:
- **All items** unified comparison table
- **Only issues** filtered to differences/unexpected/not bought
- **Grouped summary** by room/category/vendor

Unified comparison table columns:
- room
- category
- vendor
- estimate description
- actual description
- estimate total
- actual total
- difference amount
- status
- notes

Status buckets:
- price_same
- price_different
- did_not_buy
- unexpected_purchase

Summary cards at top:
- total estimated
- total actual
- net variance
- count price same
- count price different
- count not bought
- count unexpected purchases

## 5. Reports / Export
Purpose: produce something usable outside the app.

Exports:
- full reconciliation CSV
- issues only CSV
- project summary CSV

Optional later:
- PDF summary
- client-ready export

---

## Suggested app structure

```text
app/
  app.py
  db.py
  models.py
  calculations.py
  imports.py
  exports.py
  seed.py
  requirements.txt
  /pages
    1_Projects.py
    2_Estimate_Items.py
    3_Actual_Purchases.py
    4_Reconciliation.py
    5_Reports.py
  /data
    app.db
```

### File responsibilities
- `app.py`: landing page and shared navigation
- `db.py`: SQLite connection and table creation
- `models.py`: CRUD helpers
- `calculations.py`: reconciliation logic
- `imports.py`: CSV mapping/import helpers
- `exports.py`: CSV export helpers
- `pages/*`: Streamlit pages

---

## Minimal SQL schema

```sql
CREATE TABLE clients (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE projects (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  location TEXT,
  status TEXT NOT NULL DEFAULT 'active',
  start_date TEXT,
  end_date TEXT,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (client_id) REFERENCES clients(id)
);

CREATE TABLE estimate_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  line_code TEXT,
  room TEXT,
  category TEXT,
  vendor TEXT,
  description TEXT NOT NULL,
  sku TEXT,
  quantity_est REAL NOT NULL DEFAULT 1,
  unit_price_est REAL NOT NULL DEFAULT 0,
  shipping_est REAL NOT NULL DEFAULT 0,
  tax_est REAL NOT NULL DEFAULT 0,
  other_est REAL NOT NULL DEFAULT 0,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE actual_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  project_id INTEGER NOT NULL,
  matched_estimate_item_id INTEGER,
  purchase_date TEXT,
  room TEXT,
  category TEXT,
  vendor TEXT,
  description TEXT NOT NULL,
  sku TEXT,
  quantity_actual REAL NOT NULL DEFAULT 1,
  unit_price_actual REAL NOT NULL DEFAULT 0,
  shipping_actual REAL NOT NULL DEFAULT 0,
  tax_actual REAL NOT NULL DEFAULT 0,
  other_actual REAL NOT NULL DEFAULT 0,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (matched_estimate_item_id) REFERENCES estimate_items(id)
);
```

---

## Reconciliation query shape

The app can compute this in Python rather than complicated SQL for v1.

Pseudo-logic:

```python
for each estimate_item in project:
    matched_actuals = actual_items where matched_estimate_item_id == estimate_item.id
    estimate_total = calc_est_total(estimate_item)

    if no matched_actuals:
        status = "did_not_buy"
        actual_total = 0
    else:
        actual_total = sum(calc_actual_total(a) for a in matched_actuals)
        if actual_total == estimate_total:
            status = "price_same"
        else:
            status = "price_different"

    diff = actual_total - estimate_total
```

Then separately:

```python
for each actual_item where matched_estimate_item_id is null:
    status = "unexpected_purchase"
```

---

## CSV import format

### Estimate CSV expected columns
- line_code
- room
- category
- vendor
- description
- sku
- quantity
- unit_price
- shipping
- tax
- other
- notes

### Actual CSV expected columns
- purchase_date
- room
- category
- vendor
- description
- sku
- quantity
- unit_price
- shipping
- tax
- other
- notes
- matched_line_code (optional)

Import behavior:
- map source columns to target columns if headers differ
- preview before import
- validate numeric fields
- if `matched_line_code` exists, try to auto-link to estimate row

---

## Nice-to-have later, not now
- file attachments
- versioned estimates
- fuzzy matching suggestions
- multi-user sync
- login/auth
- cloud backup
- receipt OCR
- vendor dashboards
- PDF proposals

---

## What I would build first in order

### Phase 1: usable MVP
- create/select client and project
- add/edit estimate items
- add/edit actual items
- manual matching
- reconciliation screen
- CSV import/export

### Phase 2: quality of life
- summary cards
- filters
- duplicate row
- bulk edits
- import preview and validation

### Phase 3: polish
- packaged desktop app
- attachments
- smarter matching
- prettier exports

---

## Good prompt to hand to a coding agent

Build a local-first Streamlit app in Python with SQLite for tracking client project estimates versus actual purchases. The app should support clients, projects, estimate line items, and actual purchase line items. Actual items can optionally be matched to an estimate item. The app should compute reconciliation statuses: price_same, price_different, did_not_buy, and unexpected_purchase. Include pages for Projects, Estimate Items, Actual Purchases, Reconciliation, and Reports. Support CSV import/export for estimate and actual line items. Use simple, readable code organized into db.py, models.py, calculations.py, imports.py, exports.py, and Streamlit pages. Keep matching manual in v1. Use pandas for data handling and SQLite for persistence.

---

## Recommendation
Start with the MVP only. The temptation to add fuzzy matching, receipt parsing, or a fancy desktop wrapper is how this little helper app turns into a goblin.

