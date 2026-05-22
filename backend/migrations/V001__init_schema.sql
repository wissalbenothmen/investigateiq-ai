-- InvestigateIQ AI - Initial Schema
-- PostgreSQL 15+

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── Users ────────────────────────────────────────────────────────────────────
CREATE TABLE users (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    role            VARCHAR(50)  NOT NULL DEFAULT 'journalist',
    is_active       VARCHAR(5)   NOT NULL DEFAULT 'true',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_users_email ON users (email);

-- ─── Investigation Cases ──────────────────────────────────────────────────────
CREATE TABLE investigation_cases (
    id                    UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    title                 VARCHAR(512) NOT NULL,
    description           TEXT,
    status                VARCHAR(50)  NOT NULL DEFAULT 'active',
    -- active | archived | closed | suspended
    classification        VARCHAR(50)  NOT NULL DEFAULT 'confidential',
    -- public | restricted | confidential | top_secret
    lead_investigator_id  UUID,
    tags                  TEXT         NOT NULL DEFAULT '[]',
    storage_quota_bytes   BIGINT       NOT NULL DEFAULT 107374182400,
    storage_used_bytes    BIGINT       NOT NULL DEFAULT 0,
    encryption_key_id     VARCHAR(255),
    created_by_id         UUID,
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_investigation_cases_title      ON investigation_cases (title);
CREATE INDEX ix_investigation_cases_status     ON investigation_cases (status);
CREATE INDEX ix_investigation_cases_lead       ON investigation_cases (lead_investigator_id);
CREATE INDEX ix_investigation_cases_created_at ON investigation_cases (created_at);

-- ─── Investigative Documents ──────────────────────────────────────────────────
CREATE TABLE investigative_documents (
    id                       UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id                  UUID         NOT NULL REFERENCES investigation_cases (id),
    filename                 VARCHAR(512) NOT NULL,
    content_type             VARCHAR(100) NOT NULL,
    doc_type                 VARCHAR(50)  NOT NULL DEFAULT 'public_record',
    -- public_record | court_filing | financial | correspondence | media | social_media | other
    file_size_bytes          BIGINT       NOT NULL DEFAULT 0,
    page_count               INTEGER      NOT NULL DEFAULT 0,
    language_detected        VARCHAR(20)  NOT NULL DEFAULT 'en',
    ocr_text                 TEXT,
    entities_extracted       TEXT         NOT NULL DEFAULT '{}',
    source_credibility_score INTEGER      NOT NULL DEFAULT 50,
    tlp_classification       VARCHAR(50)  NOT NULL DEFAULT 'amber',
    -- white | green | amber | red
    ingestion_status         VARCHAR(50)  NOT NULL DEFAULT 'queued',
    -- queued | processing | complete | failed
    blob_uri                 VARCHAR(512),
    sha256_hash              VARCHAR(64),
    uploaded_by_id           UUID,
    created_at               TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at               TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_investigative_documents_case_id    ON investigative_documents (case_id);
CREATE INDEX ix_investigative_documents_filename   ON investigative_documents (filename);
CREATE INDEX ix_investigative_documents_doc_type   ON investigative_documents (doc_type);
CREATE INDEX ix_investigative_documents_sha256     ON investigative_documents (sha256_hash);
CREATE INDEX ix_investigative_documents_created_at ON investigative_documents (created_at);

-- ─── Entities ─────────────────────────────────────────────────────────────────
CREATE TABLE entities (
    id                  UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id             UUID         NOT NULL REFERENCES investigation_cases (id),
    canonical_name      VARCHAR(512) NOT NULL,
    entity_type         VARCHAR(50)  NOT NULL,
    -- person | organization | location | financial_account | phone | email | vehicle | other
    aliases             TEXT         NOT NULL DEFAULT '[]',
    risk_level          VARCHAR(50)  NOT NULL DEFAULT 'unknown',
    -- unknown | low | medium | high | critical
    linked_cases        TEXT         NOT NULL DEFAULT '[]',
    mention_count       INTEGER      NOT NULL DEFAULT 0,
    first_seen_doc_id   UUID,
    embedding_vector    BYTEA,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_entities_case_id        ON entities (case_id);
CREATE INDEX ix_entities_canonical_name ON entities (canonical_name);
CREATE INDEX ix_entities_entity_type    ON entities (entity_type);
CREATE INDEX ix_entities_created_at     ON entities (created_at);

-- ─── Entity Connections ───────────────────────────────────────────────────────
CREATE TABLE entity_connections (
    id               UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id          UUID        NOT NULL REFERENCES investigation_cases (id),
    from_entity_id   UUID        NOT NULL REFERENCES entities (id),
    to_entity_id     UUID        NOT NULL REFERENCES entities (id),
    connection_type  VARCHAR(50) NOT NULL,
    -- associate | family | employer | financial | communication | co_location | adversarial
    evidence_docs    TEXT        NOT NULL DEFAULT '[]',
    confidence       INTEGER     NOT NULL DEFAULT 50,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_entity_connections_case_id        ON entity_connections (case_id);
CREATE INDEX ix_entity_connections_from_entity    ON entity_connections (from_entity_id);
CREATE INDEX ix_entity_connections_to_entity      ON entity_connections (to_entity_id);
CREATE INDEX ix_entity_connections_type           ON entity_connections (connection_type);
CREATE INDEX ix_entity_connections_created_at     ON entity_connections (created_at);

-- ─── Sources ──────────────────────────────────────────────────────────────────
CREATE TABLE sources (
    id                       UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id                  UUID        NOT NULL REFERENCES investigation_cases (id),
    source_type              VARCHAR(50) NOT NULL,
    -- whistleblower | witness | document | public_record | open_source | informant
    credibility_score        INTEGER     NOT NULL DEFAULT 50,
    protection_level         VARCHAR(50) NOT NULL DEFAULT 'anonymous',
    -- anonymous | protected | identified
    corroboration_count      INTEGER     NOT NULL DEFAULT 0,
    document_type_diversity  INTEGER     NOT NULL DEFAULT 0,
    last_corroborated_at     TIMESTAMPTZ,
    created_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at               TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_sources_case_id    ON sources (case_id);
CREATE INDEX ix_sources_created_at ON sources (created_at);

-- ─── Timeline Events ──────────────────────────────────────────────────────────
CREATE TABLE timeline_events (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id       UUID        NOT NULL REFERENCES investigation_cases (id),
    event_date    DATE        NOT NULL,
    description   TEXT        NOT NULL,
    entity_ids    TEXT        NOT NULL DEFAULT '[]',
    document_ids  TEXT        NOT NULL DEFAULT '[]',
    significance  VARCHAR(50) NOT NULL DEFAULT 'medium',
    -- low | medium | high | critical
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_timeline_events_case_id        ON timeline_events (case_id);
CREATE INDEX ix_timeline_events_event_date     ON timeline_events (event_date);
CREATE INDEX ix_timeline_events_significance   ON timeline_events (significance);
CREATE INDEX ix_timeline_events_created_at     ON timeline_events (created_at);

-- ─── Audit Logs ───────────────────────────────────────────────────────────────
CREATE TABLE audit_logs (
    id             BIGSERIAL    PRIMARY KEY,
    actor_id       UUID         NOT NULL,
    action_type    VARCHAR(100) NOT NULL,
    target_type    VARCHAR(100) NOT NULL,
    target_id      UUID         NOT NULL,
    timestamp      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    ip_hash        VARCHAR(255),
    metadata_json  TEXT         NOT NULL DEFAULT '{}'
);

CREATE INDEX ix_audit_logs_actor_id    ON audit_logs (actor_id);
CREATE INDEX ix_audit_logs_action_type ON audit_logs (action_type);
CREATE INDEX ix_audit_logs_target_type ON audit_logs (target_type);
CREATE INDEX ix_audit_logs_target_id   ON audit_logs (target_id);
CREATE INDEX ix_audit_logs_timestamp   ON audit_logs (timestamp);

-- ─── Updated_at triggers ──────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_investigation_cases_updated_at
    BEFORE UPDATE ON investigation_cases
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_investigative_documents_updated_at
    BEFORE UPDATE ON investigative_documents
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_entities_updated_at
    BEFORE UPDATE ON entities
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_entity_connections_updated_at
    BEFORE UPDATE ON entity_connections
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_sources_updated_at
    BEFORE UPDATE ON sources
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_timeline_events_updated_at
    BEFORE UPDATE ON timeline_events
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
