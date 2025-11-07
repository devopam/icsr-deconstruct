-- ICSR Database Schema
-- Supports E2B R3 and HL7 formats with regulator-specific extensions

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- Core Tables
-- =====================================================

-- Main ICSR Report Table
CREATE TABLE icsr_report (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    -- Identification
    safety_report_id VARCHAR(100) NOT NULL UNIQUE, -- Primary source report identifier
    safety_report_version VARCHAR(20),
    sender_type VARCHAR(50), -- Regulator, Manufacturer, Healthcare Professional, etc.
    sender_organization VARCHAR(255),
    receiver_type VARCHAR(50),
    receiver_organization VARCHAR(255),

    -- Report metadata
    report_type VARCHAR(50) NOT NULL, -- Spontaneous, Study, Other
    report_format VARCHAR(20) NOT NULL, -- E2B_R3, HL7
    serious BOOLEAN NOT NULL DEFAULT FALSE,
    seriousness_criteria JSONB, -- death, life_threatening, hospitalization, etc.

    -- Dates
    receipt_date TIMESTAMP,
    first_receive_date TIMESTAMP,
    most_recent_info_date TIMESTAMP,
    transmission_date TIMESTAMP,

    -- Source information
    report_source_country VARCHAR(3), -- ISO 3166-1 alpha-3
    occurrence_country VARCHAR(3),
    primary_source_country VARCHAR(3),

    -- Regulator information
    regulator_name VARCHAR(100), -- FDA, EMA, HealthCanada, MFDS (Korea), etc.
    regulator_case_number VARCHAR(100),
    regulator_received_date TIMESTAMP,

    -- Document link
    original_file_path TEXT,
    original_file_checksum VARCHAR(64),

    -- Processing metadata
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_status VARCHAR(50) DEFAULT 'PROCESSED', -- PROCESSED, PENDING, ERROR
    error_details TEXT,

    -- Raw XML storage for reference
    raw_xml_content TEXT,

    -- Indexes
    CONSTRAINT chk_report_format CHECK (report_format IN ('E2B_R3', 'HL7'))
);

CREATE INDEX idx_icsr_report_safety_id ON icsr_report(safety_report_id);
CREATE INDEX idx_icsr_report_receipt_date ON icsr_report(receipt_date);
CREATE INDEX idx_icsr_report_regulator ON icsr_report(regulator_name);
CREATE INDEX idx_icsr_report_country ON icsr_report(occurrence_country);
CREATE INDEX idx_icsr_report_status ON icsr_report(processing_status);

-- Patient Information
CREATE TABLE patient (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- Demographics
    patient_initials VARCHAR(10),
    age_at_event NUMERIC(5, 2),
    age_unit VARCHAR(20), -- years, months, weeks, days, hours
    date_of_birth DATE,
    gestational_age NUMERIC(3, 1), -- in weeks
    gestational_age_unit VARCHAR(20),

    -- Patient characteristics
    sex VARCHAR(20), -- Male, Female, Unknown
    weight NUMERIC(7, 2), -- in kg
    height NUMERIC(6, 2), -- in cm

    -- Pregnancy information
    last_menstrual_period_date DATE,

    -- Death information
    patient_death_date DATE,
    autopsy_performed BOOLEAN,

    -- Parent information (for pediatric cases)
    parent_age NUMERIC(5, 2),
    parent_age_unit VARCHAR(20),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_sex CHECK (sex IN ('Male', 'Female', 'Unknown', 'Not Applicable'))
);

CREATE INDEX idx_patient_report ON patient(icsr_report_id);

-- Medical History
CREATE TABLE medical_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patient(id) ON DELETE CASCADE,

    -- Medical history episode
    condition_meddra_code VARCHAR(20),
    condition_meddra_version VARCHAR(10),
    condition_term TEXT NOT NULL,
    start_date DATE,
    end_date DATE,
    continuing BOOLEAN,

    -- Family history flag
    family_history BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_medical_history_patient ON medical_history(patient_id);
CREATE INDEX idx_medical_history_meddra ON medical_history(condition_meddra_code);

-- Adverse Event / Reaction
CREATE TABLE adverse_event (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patient(id) ON DELETE CASCADE,

    -- Event identification
    reaction_meddra_code VARCHAR(20),
    reaction_meddra_version VARCHAR(10),
    reaction_term TEXT NOT NULL,

    -- Event details
    start_date DATE,
    end_date DATE,
    duration NUMERIC(10, 2),
    duration_unit VARCHAR(20), -- years, months, days, hours, minutes
    outcome VARCHAR(50), -- recovered, recovering, not recovered, fatal, unknown

    -- Seriousness
    serious BOOLEAN DEFAULT FALSE,
    seriousness_criteria JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_outcome CHECK (outcome IN ('recovered', 'recovering', 'not_recovered', 'recovered_with_sequelae', 'fatal', 'unknown'))
);

CREATE INDEX idx_adverse_event_patient ON adverse_event(patient_id);
CREATE INDEX idx_adverse_event_meddra ON adverse_event(reaction_meddra_code);
CREATE INDEX idx_adverse_event_serious ON adverse_event(serious);

-- Product (Medications/Drugs/Devices)
CREATE TABLE product (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patient(id) ON DELETE CASCADE,

    -- Product characterization
    product_characterization VARCHAR(50) NOT NULL, -- suspect, concomitant, interacting

    -- Product identification
    product_name VARCHAR(500) NOT NULL,
    active_substance_name VARCHAR(500),

    -- WHO Drug Dictionary codes
    who_drug_code VARCHAR(20),
    who_drug_term VARCHAR(500),

    -- ATC codes
    atc_code VARCHAR(20),

    -- Dosage information
    dosage_text TEXT,
    dose_amount NUMERIC(15, 4),
    dose_unit VARCHAR(50),
    pharmaceutical_form VARCHAR(100),
    route_of_administration VARCHAR(100),
    frequency TEXT,

    -- Dates
    start_date DATE,
    end_date DATE,

    -- Drug details
    batch_lot_number VARCHAR(100),
    indication_meddra_code VARCHAR(20),
    indication_text TEXT,

    -- Actions taken
    action_taken VARCHAR(100), -- drug withdrawn, dose reduced, dose increased, etc.

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_product_char CHECK (product_characterization IN ('suspect', 'concomitant', 'interacting'))
);

CREATE INDEX idx_product_patient ON product(patient_id);
CREATE INDEX idx_product_characterization ON product(product_characterization);
CREATE INDEX idx_product_name ON product(product_name);
CREATE INDEX idx_product_who_code ON product(who_drug_code);

-- Reporter / Primary Source
CREATE TABLE reporter (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- Reporter identification
    reporter_type VARCHAR(100), -- physician, pharmacist, other health professional, lawyer, consumer
    qualification VARCHAR(100),

    -- Reporter details
    given_name VARCHAR(100),
    family_name VARCHAR(100),
    organization VARCHAR(255),
    department VARCHAR(255),
    street VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(100),
    postcode VARCHAR(20),
    country VARCHAR(3), -- ISO 3166-1 alpha-3

    -- Contact (usually anonymized in real reports)
    telephone VARCHAR(50),
    email VARCHAR(100),

    -- Report context
    literature_reference TEXT,
    study_name TEXT,
    study_sponsor TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reporter_report ON reporter(icsr_report_id);
CREATE INDEX idx_reporter_type ON reporter(reporter_type);

-- Laboratory Test Results
CREATE TABLE laboratory_test (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL REFERENCES patient(id) ON DELETE CASCADE,

    -- Test identification
    test_name TEXT NOT NULL,
    test_code VARCHAR(50), -- LOINC or other coding system

    -- Results
    test_result VARCHAR(500),
    test_result_unit VARCHAR(50),
    low_range VARCHAR(50),
    high_range VARCHAR(50),

    -- Interpretation
    result_interpretation VARCHAR(100), -- normal, abnormal, high, low, etc.

    -- Timing
    test_date DATE,

    -- Additional comments
    comments TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_laboratory_test_patient ON laboratory_test(patient_id);
CREATE INDEX idx_laboratory_test_date ON laboratory_test(test_date);

-- Narrative/Comments
CREATE TABLE narrative (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    narrative_type VARCHAR(50), -- case_summary, sender_comment, additional_info
    narrative_text TEXT NOT NULL,
    language VARCHAR(10), -- ISO 639-1

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_narrative_report ON narrative(icsr_report_id);

-- =====================================================
-- Regulator-Specific Extensions
-- =====================================================

-- FDA-Specific Data (MedWatch, FAERS)
CREATE TABLE fda_extension (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- FDA identifiers
    fda_case_number VARCHAR(100),
    fda_version_number INTEGER,

    -- FDA-specific fields
    manufacturer_control_number VARCHAR(100),
    report_source_qualifier VARCHAR(50), -- foreign, literature, etc.

    -- MedWatch specific
    medwatch_form_type VARCHAR(50), -- 3500, 3500A

    -- FDA date received
    fda_received_date DATE,

    -- FDA outcome
    fda_outcome VARCHAR(100),

    -- Additional FDA fields
    suspect_product_manufacturer TEXT,
    event_location VARCHAR(100),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_fda_case UNIQUE (icsr_report_id)
);

CREATE INDEX idx_fda_case_number ON fda_extension(fda_case_number);

-- EMA-Specific Data (EudraVigilance)
CREATE TABLE ema_extension (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- EMA identifiers
    eudravigilance_number VARCHAR(100),
    local_reference_number VARCHAR(100),

    -- EMA-specific fields
    worldwide_unique_case_id VARCHAR(100),
    eu_local_number VARCHAR(100),

    -- EMA report classification
    report_classification VARCHAR(50), -- Serious, Non-serious

    -- EMA regulatory fields
    regulatory_activity VARCHAR(100),
    marketing_authorization_number VARCHAR(100),
    marketing_authorization_holder TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_ema_case UNIQUE (icsr_report_id)
);

CREATE INDEX idx_ema_ev_number ON ema_extension(eudravigilance_number);

-- Health Canada-Specific Data
CREATE TABLE health_canada_extension (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- Health Canada identifiers
    hc_report_number VARCHAR(100),
    hc_version_number INTEGER,

    -- Health Canada specific fields
    din_number VARCHAR(50), -- Drug Identification Number
    mah_name TEXT, -- Market Authorization Holder

    -- Canadian reporting fields
    report_type_canada VARCHAR(100),
    domestic_foreign VARCHAR(20), -- Domestic or Foreign

    -- Health Canada dates
    hc_received_date DATE,
    hc_assessed_date DATE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_hc_case UNIQUE (icsr_report_id)
);

CREATE INDEX idx_hc_report_number ON health_canada_extension(hc_report_number);

-- Korea MFDS-Specific Data (Ministry of Food and Drug Safety)
CREATE TABLE korea_mfds_extension (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icsr_report_id UUID NOT NULL REFERENCES icsr_report(id) ON DELETE CASCADE,

    -- Korea MFDS identifiers
    mfds_case_number VARCHAR(100),
    mfds_version_number INTEGER,

    -- Korea-specific fields
    kfda_product_code VARCHAR(50),
    approval_number VARCHAR(100),

    -- Korea reporting fields
    korea_report_type VARCHAR(100),
    reporter_type_korea VARCHAR(100),

    -- MFDS dates
    mfds_received_date DATE,

    -- Korean product information
    korean_product_name TEXT,
    manufacturer_korea TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_mfds_case UNIQUE (icsr_report_id)
);

CREATE INDEX idx_mfds_case_number ON korea_mfds_extension(mfds_case_number);

-- =====================================================
-- Audit and Change Tracking
-- =====================================================

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    operation VARCHAR(20) NOT NULL, -- INSERT, UPDATE, DELETE
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    old_values JSONB,
    new_values JSONB
);

CREATE INDEX idx_audit_log_table ON audit_log(table_name);
CREATE INDEX idx_audit_log_record ON audit_log(record_id);
CREATE INDEX idx_audit_log_time ON audit_log(changed_at);

-- =====================================================
-- Views for Common Queries
-- =====================================================

-- Complete ICSR Report View
CREATE VIEW v_complete_icsr_report AS
SELECT
    r.id AS report_id,
    r.safety_report_id,
    r.report_type,
    r.report_format,
    r.serious,
    r.regulator_name,
    r.occurrence_country,
    r.receipt_date,
    p.sex AS patient_sex,
    p.age_at_event AS patient_age,
    p.age_unit AS patient_age_unit,
    COUNT(DISTINCT ae.id) AS adverse_event_count,
    COUNT(DISTINCT pr.id) AS product_count,
    COUNT(DISTINCT rep.id) AS reporter_count
FROM icsr_report r
LEFT JOIN patient p ON r.id = p.icsr_report_id
LEFT JOIN adverse_event ae ON p.id = ae.patient_id
LEFT JOIN product pr ON p.id = pr.patient_id
LEFT JOIN reporter rep ON r.id = rep.icsr_report_id
GROUP BY r.id, p.id;

-- Serious Adverse Events View
CREATE VIEW v_serious_adverse_events AS
SELECT
    r.safety_report_id,
    r.regulator_name,
    r.occurrence_country,
    ae.reaction_term,
    ae.reaction_meddra_code,
    ae.outcome,
    ae.seriousness_criteria,
    pr.product_name,
    pr.active_substance_name
FROM icsr_report r
JOIN patient p ON r.id = p.icsr_report_id
JOIN adverse_event ae ON p.id = ae.patient_id AND ae.serious = TRUE
LEFT JOIN product pr ON p.id = pr.patient_id AND pr.product_characterization = 'suspect';
