CREATE TABLE mf_sips (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id),
    code       INT NOT NULL REFERENCES mf_schemes(code),
    broker     TEXT NOT NULL,
    amount     NUMERIC(18,2) NOT NULL CHECK (amount > 0),
    day        INT NOT NULL CHECK (day BETWEEN 1 AND 31),
    start_date DATE NOT NULL,
    end_date   DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE mf_sip_instalments (
    sip_id         UUID NOT NULL REFERENCES mf_sips(id) ON DELETE CASCADE,
    due            DATE NOT NULL,
    transaction_id UUID REFERENCES mf_transactions(id) ON DELETE SET NULL,
    PRIMARY KEY (sip_id, due)
);
CREATE INDEX idx_mf_sip_instalments_tx ON mf_sip_instalments (transaction_id);
