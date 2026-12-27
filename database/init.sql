
CREATE TABLE IF NOT EXISTS annual_plans (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS monthly_plans (
    id SERIAL PRIMARY KEY,
    annual_plan_id INTEGER NOT NULL
        REFERENCES annual_plans(id) ON DELETE CASCADE,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    target NUMERIC(20,2) NOT NULL DEFAULT 0,
    achievement_rate DOUBLE PRECISION NOT NULL DEFAULT 100,
    weekly_shares VARCHAR(100) NOT NULL DEFAULT '30,25,20,25',
    UNIQUE (annual_plan_id, month)
);

CREATE TABLE IF NOT EXISTS gateways (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    share_percent DOUBLE PRECISION NOT NULL DEFAULT 0,
    settlement_days INTEGER NOT NULL DEFAULT 1,
    fee_percent DOUBLE PRECISION NOT NULL DEFAULT 0,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS weekly_actual_cashins (
    id SERIAL PRIMARY KEY,
    plan_year INTEGER NOT NULL,
    plan_month INTEGER NOT NULL,
    week_number INTEGER NOT NULL CHECK (week_number BETWEEN 1 AND 13),
    actual_amount NUMERIC(20,2) NOT NULL DEFAULT 0,
    UNIQUE (plan_year, plan_month, week_number)
);

CREATE TABLE IF NOT EXISTS marketing_media (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS marketing_weekly_budgets (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    medium_id INTEGER NOT NULL
        REFERENCES marketing_media(id) ON DELETE CASCADE,
    week_number INTEGER NOT NULL CHECK (week_number BETWEEN 1 AND 4),
    approved_budget NUMERIC(20,2) NOT NULL DEFAULT 0,
    actual_spend NUMERIC(20,2) NOT NULL DEFAULT 0,
    UNIQUE (year, month, medium_id, week_number)
);

INSERT INTO gateways
(name, share_percent, settlement_days, fee_percent)
VALUES
('Direct Gateway', 0, 1, 0),
('DigiPay', 0, 10, 0),
('DigiFy', 0, 15, 0),
('Other BNPL', 0, 15, 0)
ON CONFLICT (name) DO NOTHING;

INSERT INTO marketing_media (name)
VALUES
('Takhfifhot'),
('Offerto'),
('Off Channel'),
('affiliate Commission'),
('Creative'),
('Social ads'),
('SMS'),
('Torob'),
('Snappay ads'),
('SnappPay Voucher cost'),
('Gads'),
('Seo'),
('DigiPay Voucher Cost'),
('Prize'),
('Game'),
('Design')
ON CONFLICT (name) DO NOTHING;
