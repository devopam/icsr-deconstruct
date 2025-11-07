"""SQLAlchemy models for ICSR database."""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class ICSRReport(Base):
    """Main ICSR Report table."""

    __tablename__ = "icsr_report"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Identification
    safety_report_id = Column(String(100), nullable=False, unique=True, index=True)
    safety_report_version = Column(String(20))
    sender_type = Column(String(50))
    sender_organization = Column(String(255))
    receiver_type = Column(String(50))
    receiver_organization = Column(String(255))

    # Report metadata
    report_type = Column(String(50), nullable=False)
    report_format = Column(String(20), nullable=False)
    serious = Column(Boolean, nullable=False, default=False)
    seriousness_criteria = Column(JSONB)

    # Dates
    receipt_date = Column(DateTime, index=True)
    first_receive_date = Column(DateTime)
    most_recent_info_date = Column(DateTime)
    transmission_date = Column(DateTime)

    # Source information
    report_source_country = Column(String(3), index=True)
    occurrence_country = Column(String(3), index=True)
    primary_source_country = Column(String(3))

    # Regulator information
    regulator_name = Column(String(100), index=True)
    regulator_case_number = Column(String(100))
    regulator_received_date = Column(DateTime)

    # Document link
    original_file_path = Column(Text)
    original_file_checksum = Column(String(64))

    # Processing metadata
    ingestion_timestamp = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    processing_status = Column(String(50), default="PROCESSED", index=True)
    error_details = Column(Text)

    # Raw XML storage
    raw_xml_content = Column(Text)

    # Relationships
    patients = relationship("Patient", back_populates="icsr_report", cascade="all, delete-orphan")
    reporters = relationship("Reporter", back_populates="icsr_report", cascade="all, delete-orphan")
    narratives = relationship("Narrative", back_populates="icsr_report", cascade="all, delete-orphan")
    fda_extension = relationship("FDAExtension", back_populates="icsr_report", uselist=False, cascade="all, delete-orphan")
    ema_extension = relationship("EMAExtension", back_populates="icsr_report", uselist=False, cascade="all, delete-orphan")
    health_canada_extension = relationship("HealthCanadaExtension", back_populates="icsr_report", uselist=False, cascade="all, delete-orphan")
    korea_mfds_extension = relationship("KoreaMFDSExtension", back_populates="icsr_report", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("report_format IN ('E2B_R3', 'HL7')", name="chk_report_format"),
    )

    def __repr__(self):
        return f"<ICSRReport(id={self.id}, safety_report_id={self.safety_report_id})>"


class Patient(Base):
    """Patient information table."""

    __tablename__ = "patient"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, index=True)

    # Demographics
    patient_initials = Column(String(10))
    age_at_event = Column(Numeric(5, 2))
    age_unit = Column(String(20))
    date_of_birth = Column(Date)
    gestational_age = Column(Numeric(3, 1))
    gestational_age_unit = Column(String(20))

    # Patient characteristics
    sex = Column(String(20))
    weight = Column(Numeric(7, 2))
    height = Column(Numeric(6, 2))

    # Pregnancy information
    last_menstrual_period_date = Column(Date)

    # Death information
    patient_death_date = Column(Date)
    autopsy_performed = Column(Boolean)

    # Parent information
    parent_age = Column(Numeric(5, 2))
    parent_age_unit = Column(String(20))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="patients")
    medical_histories = relationship("MedicalHistory", back_populates="patient", cascade="all, delete-orphan")
    adverse_events = relationship("AdverseEvent", back_populates="patient", cascade="all, delete-orphan")
    products = relationship("Product", back_populates="patient", cascade="all, delete-orphan")
    laboratory_tests = relationship("LaboratoryTest", back_populates="patient", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("sex IN ('Male', 'Female', 'Unknown', 'Not Applicable')", name="chk_sex"),
    )

    def __repr__(self):
        return f"<Patient(id={self.id}, sex={self.sex}, age={self.age_at_event})>"


class MedicalHistory(Base):
    """Medical history table."""

    __tablename__ = "medical_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patient.id", ondelete="CASCADE"), nullable=False, index=True)

    # Medical history episode
    condition_meddra_code = Column(String(20), index=True)
    condition_meddra_version = Column(String(10))
    condition_term = Column(Text, nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    continuing = Column(Boolean)

    # Family history flag
    family_history = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="medical_histories")

    def __repr__(self):
        return f"<MedicalHistory(id={self.id}, condition={self.condition_term})>"


class AdverseEvent(Base):
    """Adverse event/reaction table."""

    __tablename__ = "adverse_event"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patient.id", ondelete="CASCADE"), nullable=False, index=True)

    # Event identification
    reaction_meddra_code = Column(String(20), index=True)
    reaction_meddra_version = Column(String(10))
    reaction_term = Column(Text, nullable=False)

    # Event details
    start_date = Column(Date)
    end_date = Column(Date)
    duration = Column(Numeric(10, 2))
    duration_unit = Column(String(20))
    outcome = Column(String(50))

    # Seriousness
    serious = Column(Boolean, default=False, index=True)
    seriousness_criteria = Column(JSONB)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="adverse_events")

    __table_args__ = (
        CheckConstraint(
            "outcome IN ('recovered', 'recovering', 'not_recovered', 'recovered_with_sequelae', 'fatal', 'unknown')",
            name="chk_outcome"
        ),
    )

    def __repr__(self):
        return f"<AdverseEvent(id={self.id}, reaction={self.reaction_term}, serious={self.serious})>"


class Product(Base):
    """Product (medications/drugs/devices) table."""

    __tablename__ = "product"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patient.id", ondelete="CASCADE"), nullable=False, index=True)

    # Product characterization
    product_characterization = Column(String(50), nullable=False, index=True)

    # Product identification
    product_name = Column(String(500), nullable=False, index=True)
    active_substance_name = Column(String(500))

    # WHO Drug Dictionary codes
    who_drug_code = Column(String(20), index=True)
    who_drug_term = Column(String(500))

    # ATC codes
    atc_code = Column(String(20))

    # Dosage information
    dosage_text = Column(Text)
    dose_amount = Column(Numeric(15, 4))
    dose_unit = Column(String(50))
    pharmaceutical_form = Column(String(100))
    route_of_administration = Column(String(100))
    frequency = Column(Text)

    # Dates
    start_date = Column(Date)
    end_date = Column(Date)

    # Drug details
    batch_lot_number = Column(String(100))
    indication_meddra_code = Column(String(20))
    indication_text = Column(Text)

    # Actions taken
    action_taken = Column(String(100))

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="products")

    __table_args__ = (
        CheckConstraint("product_characterization IN ('suspect', 'concomitant', 'interacting')", name="chk_product_char"),
    )

    def __repr__(self):
        return f"<Product(id={self.id}, name={self.product_name}, characterization={self.product_characterization})>"


class Reporter(Base):
    """Reporter/primary source table."""

    __tablename__ = "reporter"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, index=True)

    # Reporter identification
    reporter_type = Column(String(100), index=True)
    qualification = Column(String(100))

    # Reporter details
    given_name = Column(String(100))
    family_name = Column(String(100))
    organization = Column(String(255))
    department = Column(String(255))
    street = Column(String(255))
    city = Column(String(100))
    state = Column(String(100))
    postcode = Column(String(20))
    country = Column(String(3))

    # Contact
    telephone = Column(String(50))
    email = Column(String(100))

    # Report context
    literature_reference = Column(Text)
    study_name = Column(Text)
    study_sponsor = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="reporters")

    def __repr__(self):
        return f"<Reporter(id={self.id}, type={self.reporter_type})>"


class LaboratoryTest(Base):
    """Laboratory test results table."""

    __tablename__ = "laboratory_test"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patient.id", ondelete="CASCADE"), nullable=False, index=True)

    # Test identification
    test_name = Column(Text, nullable=False)
    test_code = Column(String(50))

    # Results
    test_result = Column(String(500))
    test_result_unit = Column(String(50))
    low_range = Column(String(50))
    high_range = Column(String(50))

    # Interpretation
    result_interpretation = Column(String(100))

    # Timing
    test_date = Column(Date, index=True)

    # Additional comments
    comments = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="laboratory_tests")

    def __repr__(self):
        return f"<LaboratoryTest(id={self.id}, test={self.test_name})>"


class Narrative(Base):
    """Narrative/comments table."""

    __tablename__ = "narrative"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, index=True)

    narrative_type = Column(String(50))
    narrative_text = Column(Text, nullable=False)
    language = Column(String(10))

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="narratives")

    def __repr__(self):
        return f"<Narrative(id={self.id}, type={self.narrative_type})>"


# =====================================================
# Regulator-Specific Extension Tables
# =====================================================


class FDAExtension(Base):
    """FDA-specific data (MedWatch, FAERS)."""

    __tablename__ = "fda_extension"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, unique=True)

    # FDA identifiers
    fda_case_number = Column(String(100), index=True)
    fda_version_number = Column(Integer)

    # FDA-specific fields
    manufacturer_control_number = Column(String(100))
    report_source_qualifier = Column(String(50))

    # MedWatch specific
    medwatch_form_type = Column(String(50))

    # FDA date received
    fda_received_date = Column(Date)

    # FDA outcome
    fda_outcome = Column(String(100))

    # Additional FDA fields
    suspect_product_manufacturer = Column(Text)
    event_location = Column(String(100))

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="fda_extension")

    def __repr__(self):
        return f"<FDAExtension(id={self.id}, fda_case_number={self.fda_case_number})>"


class EMAExtension(Base):
    """EMA-specific data (EudraVigilance)."""

    __tablename__ = "ema_extension"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, unique=True)

    # EMA identifiers
    eudravigilance_number = Column(String(100), index=True)
    local_reference_number = Column(String(100))

    # EMA-specific fields
    worldwide_unique_case_id = Column(String(100))
    eu_local_number = Column(String(100))

    # EMA report classification
    report_classification = Column(String(50))

    # EMA regulatory fields
    regulatory_activity = Column(String(100))
    marketing_authorization_number = Column(String(100))
    marketing_authorization_holder = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="ema_extension")

    def __repr__(self):
        return f"<EMAExtension(id={self.id}, eudravigilance_number={self.eudravigilance_number})>"


class HealthCanadaExtension(Base):
    """Health Canada-specific data."""

    __tablename__ = "health_canada_extension"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, unique=True)

    # Health Canada identifiers
    hc_report_number = Column(String(100), index=True)
    hc_version_number = Column(Integer)

    # Health Canada specific fields
    din_number = Column(String(50))
    mah_name = Column(Text)

    # Canadian reporting fields
    report_type_canada = Column(String(100))
    domestic_foreign = Column(String(20))

    # Health Canada dates
    hc_received_date = Column(Date)
    hc_assessed_date = Column(Date)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="health_canada_extension")

    def __repr__(self):
        return f"<HealthCanadaExtension(id={self.id}, hc_report_number={self.hc_report_number})>"


class KoreaMFDSExtension(Base):
    """Korea MFDS-specific data (Ministry of Food and Drug Safety)."""

    __tablename__ = "korea_mfds_extension"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    icsr_report_id = Column(UUID(as_uuid=True), ForeignKey("icsr_report.id", ondelete="CASCADE"), nullable=False, unique=True)

    # Korea MFDS identifiers
    mfds_case_number = Column(String(100), index=True)
    mfds_version_number = Column(Integer)

    # Korea-specific fields
    kfda_product_code = Column(String(50))
    approval_number = Column(String(100))

    # Korea reporting fields
    korea_report_type = Column(String(100))
    reporter_type_korea = Column(String(100))

    # MFDS dates
    mfds_received_date = Column(Date)

    # Korean product information
    korean_product_name = Column(Text)
    manufacturer_korea = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    icsr_report = relationship("ICSRReport", back_populates="korea_mfds_extension")

    def __repr__(self):
        return f"<KoreaMFDSExtension(id={self.id}, mfds_case_number={self.mfds_case_number})>"


# =====================================================
# Audit Log
# =====================================================


class AuditLog(Base):
    """Audit log table."""

    __tablename__ = "audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    table_name = Column(String(100), nullable=False, index=True)
    record_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    operation = Column(String(20), nullable=False)
    changed_by = Column(String(100))
    changed_at = Column(DateTime, default=datetime.utcnow, index=True)
    old_values = Column(JSONB)
    new_values = Column(JSONB)

    def __repr__(self):
        return f"<AuditLog(id={self.id}, table={self.table_name}, operation={self.operation})>"
