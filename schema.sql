-- Wiremit Graduate Trainee Practical - Database Schema & Seed Data (PostgreSQL)

BEGIN;

CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone_number VARCHAR(30) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE recipients (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    full_name VARCHAR(150) NOT NULL,
    phone_number VARCHAR(30) NOT NULL,
    payout_method VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (customer_id, id)
);

CREATE TABLE transfers (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    recipient_id INTEGER NOT NULL REFERENCES recipients(id) ON DELETE RESTRICT,
    amount NUMERIC(12, 2) NOT NULL CHECK (amount >= 10.00 AND amount <= 1000.00),
    fee NUMERIC(12, 2) NOT NULL CHECK (fee >= 2.00),
    total NUMERIC(12, 2) NOT NULL CHECK (total > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_transfer_total_matches CHECK (total = amount + fee),
    CONSTRAINT fk_transfer_recipient_belongs_to_customer
        FOREIGN KEY (customer_id, recipient_id)
        REFERENCES recipients(customer_id, id)
        ON DELETE RESTRICT
);

CREATE INDEX idx_recipients_customer_id ON recipients(customer_id);
CREATE INDEX idx_transfers_customer_id ON transfers(customer_id);
CREATE INDEX idx_transfers_recipient_id ON transfers(recipient_id);
CREATE INDEX idx_transfers_status_created_at ON transfers(status, created_at);

-- Sample Data: 4 customers, 5 recipients, 11 transfers

INSERT INTO customers (full_name, email, phone_number, created_at) VALUES
    ('Tinashe Moyo', 'tinashe.moyo@example.com', '+263771100001', '2026-10-15 09:00:00+02'),
    ('Rumbidzai Chikwanda', 'rumbi.chikwanda@example.com', '+263772100002', '2026-11-02 14:20:00+02'),
    ('Farai Ncube', 'farai.ncube@example.com', '+263773100003', '2026-11-20 11:10:00+02'),
    ('Chiedza Sibanda', 'chiedza.sibanda@example.com', '+263774100004', '2026-12-01 08:30:00+02');

INSERT INTO recipients (customer_id, full_name, phone_number, payout_method, created_at) VALUES
    (1, 'Nyasha Moyo', '+263775200001', 'EcoCash USD', '2026-10-15 09:15:00+02'),
    (1, 'Tatenda Moyo', '+263776200002', 'Bank Transfer', '2026-11-10 16:00:00+02'),
    (2, 'Kudzai Chikwanda', '+263777200003', 'InnBucks', '2026-11-02 15:00:00+02'),
    (2, 'Tariro Chikwanda', '+263778200004', 'EcoCash USD', '2026-12-03 10:00:00+02'),
    (3, 'Blessing Ncube', '+263779200005', 'EcoCash USD', '2026-11-21 12:00:00+02');

-- Note: Customer 4 (Chiedza Sibanda) intentionally has no transfers for query (c).
-- Timestamps below are anchored around Dec 7, 2026 (18:17 CAT) so PENDING > 1h and
-- current-month aggregations are easy to verify.

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    -- Older PENDING transfers (> 1 hour ago)
    (1, 1, 50.00, 2.00, 52.00, 'PENDING', '2026-12-07 14:00:00+02'),
    (2, 3, 100.00, 3.00, 103.00, 'PENDING', '2026-12-07 15:15:00+02'),
    -- Recent PENDING transfer (< 1 hour ago)
    (1, 2, 25.00, 2.00, 27.00, 'PENDING', '2026-12-07 17:55:00+02'),
    -- PAID transfers in December 2026
    (1, 1, 200.00, 6.00, 206.00, 'PAID', '2026-12-02 11:30:00+02'),
    (2, 4, 150.00, 4.50, 154.50, 'PAID', '2026-12-05 16:45:00+02'),
    (3, 5, 80.00, 2.40, 82.40, 'PAID', '2026-12-06 09:20:00+02'),
    -- FAILED and CANCELLED transfers in December 2026
    (2, 3, 66.67, 2.00, 68.67, 'FAILED', '2026-12-04 13:10:00+02'),
    (1, 2, 40.00, 2.00, 42.00, 'CANCELLED', '2026-12-06 18:05:00+02'),
    -- Earlier transfers from November 2026 (outside current month)
    (1, 1, 300.00, 9.00, 309.00, 'PAID', '2026-11-18 10:00:00+02'),
    (2, 3, 120.00, 3.60, 123.60, 'PAID', '2026-11-25 17:30:00+02'),
    (3, 5, 60.00, 2.00, 62.00, 'CANCELLED', '2026-11-28 08:45:00+02');

COMMIT;