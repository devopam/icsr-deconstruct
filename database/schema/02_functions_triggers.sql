-- Database Functions and Triggers for ICSR Database

-- =====================================================
-- Trigger Function: Update timestamp
-- =====================================================

CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply timestamp trigger to relevant tables
CREATE TRIGGER trg_patient_update
    BEFORE UPDATE ON patient
    FOR EACH ROW
    EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER trg_icsr_report_update
    BEFORE UPDATE ON icsr_report
    FOR EACH ROW
    EXECUTE FUNCTION update_timestamp();

-- =====================================================
-- Audit Trigger Function
-- =====================================================

CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'DELETE') THEN
        INSERT INTO audit_log (table_name, record_id, operation, old_values)
        VALUES (TG_TABLE_NAME, OLD.id, 'DELETE', row_to_json(OLD));
        RETURN OLD;
    ELSIF (TG_OP = 'UPDATE') THEN
        INSERT INTO audit_log (table_name, record_id, operation, old_values, new_values)
        VALUES (TG_TABLE_NAME, NEW.id, 'UPDATE', row_to_json(OLD), row_to_json(NEW));
        RETURN NEW;
    ELSIF (TG_OP = 'INSERT') THEN
        INSERT INTO audit_log (table_name, record_id, operation, new_values)
        VALUES (TG_TABLE_NAME, NEW.id, 'INSERT', row_to_json(NEW));
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- Utility Functions
-- =====================================================

-- Function to get complete report summary
CREATE OR REPLACE FUNCTION get_report_summary(report_uuid UUID)
RETURNS TABLE (
    report_id UUID,
    safety_report_id VARCHAR,
    patient_count BIGINT,
    event_count BIGINT,
    product_count BIGINT,
    serious_events BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        r.id,
        r.safety_report_id,
        COUNT(DISTINCT p.id) AS patient_count,
        COUNT(DISTINCT ae.id) AS event_count,
        COUNT(DISTINCT pr.id) AS product_count,
        COUNT(DISTINCT CASE WHEN ae.serious = TRUE THEN ae.id END) AS serious_events
    FROM icsr_report r
    LEFT JOIN patient p ON r.id = p.icsr_report_id
    LEFT JOIN adverse_event ae ON p.id = ae.patient_id
    LEFT JOIN product pr ON p.id = pr.patient_id
    WHERE r.id = report_uuid
    GROUP BY r.id;
END;
$$ LANGUAGE plpgsql;

-- Function to check for duplicate reports
CREATE OR REPLACE FUNCTION check_duplicate_report(report_id_param VARCHAR)
RETURNS BOOLEAN AS $$
DECLARE
    record_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO record_count
    FROM icsr_report
    WHERE safety_report_id = report_id_param;

    RETURN record_count > 0;
END;
$$ LANGUAGE plpgsql;
