-- ============================================================
-- Şirket İçi Bütçe Planlama Sistemi — Veritabanı Şeması
-- ============================================================
-- Bu şema orta ölçekli bir şirketin bütçe yapısını modeller.
-- SQLite uyumlu, PostgreSQL'e kolayca taşınabilir.
-- ============================================================

-- Departmanlar
CREATE TABLE IF NOT EXISTS departments (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    manager     TEXT NOT NULL,
    cost_center TEXT NOT NULL UNIQUE,
    headcount   INTEGER DEFAULT 0
);

-- Bütçe Kategorileri (harcama kalemleri)
CREATE TABLE IF NOT EXISTS budget_categories (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    type            TEXT NOT NULL CHECK (type IN ('Sabit', 'Değişken')),
    parent_category TEXT NOT NULL
);

-- Bütçe Planı — yılbaşında onaylanan bütçe
CREATE TABLE IF NOT EXISTS budget_plan (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    dept_id         INTEGER NOT NULL REFERENCES departments(id),
    category_id     INTEGER NOT NULL REFERENCES budget_categories(id),
    year            INTEGER NOT NULL,
    month           INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    planned_amount  REAL NOT NULL CHECK (planned_amount >= 0),
    UNIQUE(dept_id, category_id, year, month)
);

-- Bütçe Gerçekleşmeleri — ay sonunda girilen gerçek harcamalar
CREATE TABLE IF NOT EXISTS budget_actuals (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    dept_id           INTEGER NOT NULL REFERENCES departments(id),
    category_id       INTEGER NOT NULL REFERENCES budget_categories(id),
    year              INTEGER NOT NULL,
    month             INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    actual_amount     REAL NOT NULL CHECK (actual_amount >= 0),
    transaction_date  TEXT NOT NULL,
    UNIQUE(dept_id, category_id, year, month)
);

-- Gelir — ürün/bölge bazında aylık plan ve gerçekleşme
CREATE TABLE IF NOT EXISTS revenue (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_line     TEXT NOT NULL,
    region           TEXT NOT NULL,
    year             INTEGER NOT NULL,
    month            INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    planned_revenue  REAL NOT NULL CHECK (planned_revenue >= 0),
    actual_revenue   REAL NOT NULL CHECK (actual_revenue >= 0),
    UNIQUE(product_line, region, year, month)
);

-- ============================================================
-- İNDEKSLER (sorgu performansı için)
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_budget_plan_dept_year
    ON budget_plan(dept_id, year);

CREATE INDEX IF NOT EXISTS idx_budget_plan_category
    ON budget_plan(category_id, year);

CREATE INDEX IF NOT EXISTS idx_budget_actuals_dept_year
    ON budget_actuals(dept_id, year);

CREATE INDEX IF NOT EXISTS idx_budget_actuals_category
    ON budget_actuals(category_id, year);

CREATE INDEX IF NOT EXISTS idx_revenue_product_year
    ON revenue(product_line, year);

CREATE INDEX IF NOT EXISTS idx_revenue_region_year
    ON revenue(region, year);
