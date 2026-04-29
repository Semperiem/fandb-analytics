-- ============================================================
-- UrbanBite F&B Analytics — Star Schema DDL
-- Warehouse: DuckDB (portable) | also compatible with BigQuery/Snowflake
-- ============================================================

-- ── DIMENSION: Date ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_date (
    date            DATE        PRIMARY KEY,
    year            SMALLINT    NOT NULL,
    quarter         TINYINT     NOT NULL,
    month           TINYINT     NOT NULL,
    month_name      VARCHAR(12) NOT NULL,
    week_of_year    TINYINT     NOT NULL,
    day_of_week     VARCHAR(12) NOT NULL,
    day_of_month    TINYINT     NOT NULL,
    is_weekend      BOOLEAN     NOT NULL DEFAULT FALSE,
    is_holiday      BOOLEAN     NOT NULL DEFAULT FALSE,
    holiday_name    VARCHAR(80),
    fiscal_period   VARCHAR(12)
);

-- ── DIMENSION: Restaurant ───────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_restaurant (
    restaurant_id       VARCHAR(4)  PRIMARY KEY,
    name                VARCHAR(80) NOT NULL,
    city                VARCHAR(40) NOT NULL,
    district            VARCHAR(40) NOT NULL,
    address             VARCHAR(120),
    format              VARCHAR(40),           -- Dine-in/Delivery/Takeaway
    seating_capacity    SMALLINT,
    opening_date        DATE,
    area_manager        VARCHAR(60),
    perf_multiplier     DECIMAL(4,2)           -- internal benchmark factor
);

-- ── DIMENSION: Menu Item ────────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_menu_item (
    item_id             VARCHAR(5)  PRIMARY KEY,
    item_name           VARCHAR(80) NOT NULL,
    category            VARCHAR(40) NOT NULL,
    subcategory         VARCHAR(40),
    price_vnd           INTEGER     NOT NULL,
    cost_vnd            INTEGER     NOT NULL,
    contribution_margin INTEGER     GENERATED ALWAYS AS (price_vnd - cost_vnd) VIRTUAL,
    food_cost_pct       DECIMAL(5,3),
    prep_time_min       TINYINT,
    calories            SMALLINT,
    is_active           BOOLEAN     NOT NULL DEFAULT TRUE,
    launch_date         DATE
);

-- ── DIMENSION: Customer ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_id         VARCHAR(8)  PRIMARY KEY,
    full_name           VARCHAR(80),
    gender              VARCHAR(20),
    age_group           VARCHAR(10),
    city                VARCHAR(40),
    registration_date   DATE,
    preferred_channel   VARCHAR(20),
    is_loyalty_member   BOOLEAN     NOT NULL DEFAULT FALSE,
    loyalty_tier        VARCHAR(10)           -- Bronze/Silver/Gold/Platinum
);

-- ── DIMENSION: Staff ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS dim_staff (
    staff_id            VARCHAR(6)  PRIMARY KEY,
    restaurant_id       VARCHAR(4)  REFERENCES dim_restaurant(restaurant_id),
    full_name           VARCHAR(80),
    role                VARCHAR(40),
    hire_date           DATE,
    monthly_salary_vnd  INTEGER,
    is_active           BOOLEAN     NOT NULL DEFAULT TRUE
);

-- ── FACT: Orders ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fact_orders (
    order_id            VARCHAR(12) PRIMARY KEY,
    restaurant_id       VARCHAR(4)  REFERENCES dim_restaurant(restaurant_id),
    customer_id         VARCHAR(8)  REFERENCES dim_customer(customer_id),
    order_date          DATE        REFERENCES dim_date(date),
    order_datetime      TIMESTAMP,
    order_hour          TINYINT,
    day_of_week         VARCHAR(12),
    channel             VARCHAR(20),           -- GrabFood/ShopeeFood/Walk-in/…
    order_type          VARCHAR(20),           -- Delivery/Dine-in/Takeaway
    subtotal_vnd        INTEGER,
    discount_pct        DECIMAL(4,1),
    delivery_fee_vnd    INTEGER,
    tax_vnd             INTEGER,
    total_vnd           INTEGER,
    payment_method      VARCHAR(20),
    n_items             TINYINT
);

-- ── FACT: Order Items (line-level) ──────────────────────────
CREATE TABLE IF NOT EXISTS fact_order_items (
    order_item_id       INTEGER     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id            VARCHAR(12) REFERENCES fact_orders(order_id),
    item_id             VARCHAR(5)  REFERENCES dim_menu_item(item_id),
    quantity            TINYINT     NOT NULL DEFAULT 1,
    unit_price          INTEGER     NOT NULL,
    line_subtotal       INTEGER,
    discount_amt        INTEGER     DEFAULT 0,
    line_revenue        INTEGER,               -- net of discount
    line_cogs           INTEGER
);

-- ── FACT: Daily Inventory ───────────────────────────────────
CREATE TABLE IF NOT EXISTS fact_inventory_daily (
    inventory_id        INTEGER     GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date                DATE        REFERENCES dim_date(date),
    restaurant_id       VARCHAR(4)  REFERENCES dim_restaurant(restaurant_id),
    ingredient_id       VARCHAR(7)  NOT NULL,
    ingredient_name     VARCHAR(60) NOT NULL,
    category            VARCHAR(30),
    unit                VARCHAR(10),
    unit_cost_vnd       INTEGER,
    par_level           DECIMAL(8,2),
    opening_stock       DECIMAL(8,2),
    received_qty        DECIMAL(8,2),
    theoretical_usage   DECIMAL(8,2),
    actual_usage        DECIMAL(8,2),
    waste_qty           DECIMAL(8,2),
    closing_stock       DECIMAL(8,2),
    waste_cost_vnd      DECIMAL(12,2)
);

-- ── USEFUL INDEXES ──────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_orders_date     ON fact_orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_rest     ON fact_orders(restaurant_id);
CREATE INDEX IF NOT EXISTS idx_items_order     ON fact_order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_item      ON fact_order_items(item_id);
CREATE INDEX IF NOT EXISTS idx_inv_date_rest   ON fact_inventory_daily(date, restaurant_id);
