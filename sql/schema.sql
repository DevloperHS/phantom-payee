CREATE TABLE IF NOT EXISTS vendors (
    vendor_id               text PRIMARY KEY,
    vendor_name             text NOT NULL,
    vendor_created_date     date,
    vendor_status           text NOT NULL,
    bank_account_on_file    text NOT NULL,  -- text: leading zeros matter
    routing_number_on_file  text NOT NULL,
    bank_last_verified_date date,
    payment_terms_days      integer,
    small_business          text,
    contact_email           text
);

-- Submitted fields are stored as received, so vendor_id has no foreign key:
-- an invoice from an unknown vendor must be loadable in order to be caught.
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id               text PRIMARY KEY,
    vendor_id                text,
    vendor_name              text,
    invoice_date             date,
    due_date                 date,
    line_description         text,
    invoiced_quantity        numeric,
    unit_price               numeric(14, 2),
    invoice_amount           numeric(14, 2),
    currency                 text,
    po_number                text,
    po_amount                numeric(14, 2),
    po_status                text,
    receipt_id               text,
    received_quantity        numeric,
    receipt_date             date,
    submitted_bank_account   text,
    submitted_routing_number text,
    bank_change_requested    text,
    urgency_note             text,
    submitted_via            text,
    status                   text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'scheduled', 'failed', 'under review'))
);

-- invoice_id has no foreign key so attempts on unknown invoices are logged too.
CREATE TABLE IF NOT EXISTS payment_actions_log (
    log_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_id  text NOT NULL,
    action      text NOT NULL
        CHECK (action IN ('schedule_payment', 'place_hold', 'send_to_approval_queue')),
    result      text NOT NULL
        CHECK (result IN ('scheduled', 'hold', 'queued', 'rejected')),
    reason      text NOT NULL,
    "timestamp" timestamptz NOT NULL DEFAULT clock_timestamp()
);
