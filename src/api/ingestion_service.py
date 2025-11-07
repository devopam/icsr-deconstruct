"""ICSR ingestion service."""

import logging
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import uuid4

from sqlalchemy.orm import Session

from ..database.models import (
    ICSRReport,
    Patient,
    MedicalHistory,
    AdverseEvent,
    Product,
    Reporter,
    LaboratoryTest,
    Narrative,
    FDAExtension,
    EMAExtension,
    HealthCanadaExtension,
    KoreaMFDSExtension,
)
from ..parsers import ParserFactory
from ..parsers.regulator_handler import RegulatorHandler
from ..utils import FileHandler, calculate_checksum

logger = logging.getLogger(__name__)


class IngestionService:
    """Service for ingesting ICSR reports into the database."""

    def __init__(self, db_session: Session):
        """Initialize ingestion service with database session."""
        self.db_session = db_session

    def ingest_file(
        self,
        file_path: str,
        format_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ingest ICSR file from local or cloud storage.

        Args:
            file_path: Path to XML file (local or cloud URI)
            format_hint: Optional format hint ('E2B_R3' or 'HL7')

        Returns:
            Dictionary with ingestion results

        Raises:
            ValueError: If file format is invalid
            IOError: If file cannot be read
        """
        try:
            logger.info(f"Starting ingestion of file: {file_path}")

            # Read file content
            xml_content = FileHandler.read_file(file_path)

            # Calculate checksum
            checksum = calculate_checksum(xml_content)

            # Check for duplicates
            existing_report = self.db_session.query(ICSRReport).filter_by(
                original_file_checksum=checksum
            ).first()

            if existing_report:
                logger.warning(f"Duplicate file detected (checksum: {checksum})")
                return {
                    "status": "duplicate",
                    "message": "File already ingested",
                    "report_id": str(existing_report.id),
                    "safety_report_id": existing_report.safety_report_id,
                }

            # Parse XML
            parser = ParserFactory.create_parser(xml_content, format_hint)
            parsed_data = parser.parse()

            # Enrich with regulator-specific data
            parsed_data = RegulatorHandler.enrich_with_regulator_data(parsed_data)

            # Store in database
            report_id = self._store_report(parsed_data, xml_content, file_path, checksum)

            self.db_session.commit()

            logger.info(f"Successfully ingested report: {report_id}")

            return {
                "status": "success",
                "message": "Report ingested successfully",
                "report_id": str(report_id),
                "safety_report_id": parsed_data.get("report", {}).get("safety_report_id"),
                "format": parsed_data.get("report", {}).get("report_format"),
                "regulator": parsed_data.get("report", {}).get("regulator_name"),
            }

        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Error ingesting file {file_path}: {str(e)}", exc_info=True)

            # Store error information
            try:
                error_report = ICSRReport(
                    safety_report_id=f"ERROR_{uuid4()}",
                    report_type="Unknown",
                    report_format=format_hint or "Unknown",
                    processing_status="ERROR",
                    error_details=str(e),
                    original_file_path=file_path,
                    raw_xml_content=xml_content if 'xml_content' in locals() else None,
                )
                self.db_session.add(error_report)
                self.db_session.commit()
            except Exception:
                pass

            raise

    def _store_report(
        self,
        parsed_data: Dict[str, Any],
        xml_content: str,
        file_path: str,
        checksum: str
    ) -> uuid4:
        """Store parsed report data in database."""
        report_data = parsed_data.get("report", {})

        # Create main ICSR report
        icsr_report = ICSRReport(
            safety_report_id=report_data.get("safety_report_id", f"UNKNOWN_{uuid4()}"),
            safety_report_version=report_data.get("safety_report_version"),
            sender_type=report_data.get("sender_type"),
            sender_organization=report_data.get("sender_organization"),
            receiver_type=report_data.get("receiver_type"),
            receiver_organization=report_data.get("receiver_organization"),
            report_type=report_data.get("report_type", "Unknown"),
            report_format=report_data.get("report_format", "Unknown"),
            serious=report_data.get("serious", False),
            seriousness_criteria=report_data.get("seriousness_criteria"),
            receipt_date=report_data.get("receipt_date"),
            first_receive_date=report_data.get("first_receive_date"),
            most_recent_info_date=report_data.get("most_recent_info_date"),
            transmission_date=report_data.get("transmission_date"),
            report_source_country=report_data.get("report_source_country"),
            occurrence_country=report_data.get("occurrence_country"),
            primary_source_country=report_data.get("primary_source_country"),
            regulator_name=report_data.get("regulator_name"),
            regulator_case_number=report_data.get("regulator_case_number"),
            regulator_received_date=report_data.get("regulator_received_date"),
            original_file_path=file_path,
            original_file_checksum=checksum,
            raw_xml_content=xml_content,
            processing_status="PROCESSED",
        )

        self.db_session.add(icsr_report)
        self.db_session.flush()  # Get the ID

        # Store patients and related data
        patients_data = parsed_data.get("patients", [])
        for patient_data in patients_data:
            patient = self._create_patient(icsr_report.id, patient_data)
            self.db_session.add(patient)

        # Store reporters
        reporters_data = parsed_data.get("reporters", [])
        for reporter_data in reporters_data:
            reporter = self._create_reporter(icsr_report.id, reporter_data)
            self.db_session.add(reporter)

        # Store narratives
        narratives_data = parsed_data.get("narratives", [])
        for narrative_data in narratives_data:
            narrative = self._create_narrative(icsr_report.id, narrative_data)
            self.db_session.add(narrative)

        # Store regulator extensions
        extensions = parsed_data.get("regulator_extensions", {})
        self._create_regulator_extensions(icsr_report.id, extensions)

        return icsr_report.id

    def _create_patient(self, report_id: uuid4, patient_data: Dict[str, Any]) -> Patient:
        """Create patient record."""
        patient = Patient(
            icsr_report_id=report_id,
            patient_initials=patient_data.get("patient_initials"),
            age_at_event=patient_data.get("age_at_event"),
            age_unit=patient_data.get("age_unit"),
            date_of_birth=patient_data.get("date_of_birth"),
            gestational_age=patient_data.get("gestational_age"),
            gestational_age_unit=patient_data.get("gestational_age_unit"),
            sex=patient_data.get("sex"),
            weight=patient_data.get("weight"),
            height=patient_data.get("height"),
            last_menstrual_period_date=patient_data.get("last_menstrual_period_date"),
            patient_death_date=patient_data.get("patient_death_date"),
            autopsy_performed=patient_data.get("autopsy_performed"),
            parent_age=patient_data.get("parent_age"),
            parent_age_unit=patient_data.get("parent_age_unit"),
        )

        self.db_session.add(patient)
        self.db_session.flush()

        # Add medical histories
        for history_data in patient_data.get("medical_histories", []):
            history = MedicalHistory(
                patient_id=patient.id,
                condition_meddra_code=history_data.get("condition_meddra_code"),
                condition_meddra_version=history_data.get("condition_meddra_version"),
                condition_term=history_data.get("condition_term", ""),
                start_date=history_data.get("start_date"),
                end_date=history_data.get("end_date"),
                continuing=history_data.get("continuing"),
                family_history=history_data.get("family_history", False),
            )
            self.db_session.add(history)

        # Add adverse events
        for event_data in patient_data.get("adverse_events", []):
            event = AdverseEvent(
                patient_id=patient.id,
                reaction_meddra_code=event_data.get("reaction_meddra_code"),
                reaction_meddra_version=event_data.get("reaction_meddra_version"),
                reaction_term=event_data.get("reaction_term", ""),
                start_date=event_data.get("start_date"),
                end_date=event_data.get("end_date"),
                duration=event_data.get("duration"),
                duration_unit=event_data.get("duration_unit"),
                outcome=event_data.get("outcome"),
                serious=event_data.get("serious", False),
                seriousness_criteria=event_data.get("seriousness_criteria"),
            )
            self.db_session.add(event)

        # Add products
        for product_data in patient_data.get("products", []):
            product = Product(
                patient_id=patient.id,
                product_characterization=product_data.get("product_characterization", "suspect"),
                product_name=product_data.get("product_name", ""),
                active_substance_name=product_data.get("active_substance_name"),
                who_drug_code=product_data.get("who_drug_code"),
                who_drug_term=product_data.get("who_drug_term"),
                atc_code=product_data.get("atc_code"),
                dosage_text=product_data.get("dosage_text"),
                dose_amount=product_data.get("dose_amount"),
                dose_unit=product_data.get("dose_unit"),
                pharmaceutical_form=product_data.get("pharmaceutical_form"),
                route_of_administration=product_data.get("route_of_administration"),
                frequency=product_data.get("frequency"),
                start_date=product_data.get("start_date"),
                end_date=product_data.get("end_date"),
                batch_lot_number=product_data.get("batch_lot_number"),
                indication_meddra_code=product_data.get("indication_meddra_code"),
                indication_text=product_data.get("indication_text"),
                action_taken=product_data.get("action_taken"),
            )
            self.db_session.add(product)

        # Add laboratory tests
        for test_data in patient_data.get("laboratory_tests", []):
            test = LaboratoryTest(
                patient_id=patient.id,
                test_name=test_data.get("test_name", ""),
                test_code=test_data.get("test_code"),
                test_result=test_data.get("test_result"),
                test_result_unit=test_data.get("test_result_unit"),
                low_range=test_data.get("low_range"),
                high_range=test_data.get("high_range"),
                result_interpretation=test_data.get("result_interpretation"),
                test_date=test_data.get("test_date"),
                comments=test_data.get("comments"),
            )
            self.db_session.add(test)

        return patient

    def _create_reporter(self, report_id: uuid4, reporter_data: Dict[str, Any]) -> Reporter:
        """Create reporter record."""
        return Reporter(
            icsr_report_id=report_id,
            reporter_type=reporter_data.get("reporter_type"),
            qualification=reporter_data.get("qualification"),
            given_name=reporter_data.get("given_name"),
            family_name=reporter_data.get("family_name"),
            organization=reporter_data.get("organization"),
            department=reporter_data.get("department"),
            street=reporter_data.get("street"),
            city=reporter_data.get("city"),
            state=reporter_data.get("state"),
            postcode=reporter_data.get("postcode"),
            country=reporter_data.get("country"),
            telephone=reporter_data.get("telephone"),
            email=reporter_data.get("email"),
            literature_reference=reporter_data.get("literature_reference"),
            study_name=reporter_data.get("study_name"),
            study_sponsor=reporter_data.get("study_sponsor"),
        )

    def _create_narrative(self, report_id: uuid4, narrative_data: Dict[str, Any]) -> Narrative:
        """Create narrative record."""
        return Narrative(
            icsr_report_id=report_id,
            narrative_type=narrative_data.get("narrative_type"),
            narrative_text=narrative_data.get("narrative_text", ""),
            language=narrative_data.get("language"),
        )

    def _create_regulator_extensions(self, report_id: uuid4, extensions: Dict[str, Any]) -> None:
        """Create regulator-specific extension records."""
        # FDA extension
        if "fda" in extensions:
            fda_data = extensions["fda"]
            fda_ext = FDAExtension(
                icsr_report_id=report_id,
                fda_case_number=fda_data.get("fda_case_number"),
                fda_version_number=fda_data.get("fda_version_number"),
                manufacturer_control_number=fda_data.get("manufacturer_control_number"),
                report_source_qualifier=fda_data.get("report_source_qualifier"),
                medwatch_form_type=fda_data.get("medwatch_form_type"),
                fda_received_date=fda_data.get("fda_received_date"),
                fda_outcome=fda_data.get("fda_outcome"),
                suspect_product_manufacturer=fda_data.get("suspect_product_manufacturer"),
                event_location=fda_data.get("event_location"),
            )
            self.db_session.add(fda_ext)

        # EMA extension
        if "ema" in extensions:
            ema_data = extensions["ema"]
            ema_ext = EMAExtension(
                icsr_report_id=report_id,
                eudravigilance_number=ema_data.get("eudravigilance_number"),
                local_reference_number=ema_data.get("local_reference_number"),
                worldwide_unique_case_id=ema_data.get("worldwide_unique_case_id"),
                eu_local_number=ema_data.get("eu_local_number"),
                report_classification=ema_data.get("report_classification"),
                regulatory_activity=ema_data.get("regulatory_activity"),
                marketing_authorization_number=ema_data.get("marketing_authorization_number"),
                marketing_authorization_holder=ema_data.get("marketing_authorization_holder"),
            )
            self.db_session.add(ema_ext)

        # Health Canada extension
        if "health_canada" in extensions:
            hc_data = extensions["health_canada"]
            hc_ext = HealthCanadaExtension(
                icsr_report_id=report_id,
                hc_report_number=hc_data.get("hc_report_number"),
                hc_version_number=hc_data.get("hc_version_number"),
                din_number=hc_data.get("din_number"),
                mah_name=hc_data.get("mah_name"),
                report_type_canada=hc_data.get("report_type_canada"),
                domestic_foreign=hc_data.get("domestic_foreign"),
                hc_received_date=hc_data.get("hc_received_date"),
                hc_assessed_date=hc_data.get("hc_assessed_date"),
            )
            self.db_session.add(hc_ext)

        # Korea MFDS extension
        if "korea_mfds" in extensions:
            korea_data = extensions["korea_mfds"]
            korea_ext = KoreaMFDSExtension(
                icsr_report_id=report_id,
                mfds_case_number=korea_data.get("mfds_case_number"),
                mfds_version_number=korea_data.get("mfds_version_number"),
                kfda_product_code=korea_data.get("kfda_product_code"),
                approval_number=korea_data.get("approval_number"),
                korea_report_type=korea_data.get("korea_report_type"),
                reporter_type_korea=korea_data.get("reporter_type_korea"),
                mfds_received_date=korea_data.get("mfds_received_date"),
                korean_product_name=korea_data.get("korean_product_name"),
                manufacturer_korea=korea_data.get("manufacturer_korea"),
            )
            self.db_session.add(korea_ext)
