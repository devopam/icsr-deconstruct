#!/usr/bin/env python
"""Example usage of ICSR ingestion system."""

import logging
from src.api.ingestion_service import IngestionService
from src.database import init_db, get_db_session
from src.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def example_ingest_local_file():
    """Example: Ingest a local XML file."""
    settings = get_settings()

    # Initialize database
    init_db(settings.database_url)

    # Ingest file
    with get_db_session() as db:
        service = IngestionService(db)

        try:
            result = service.ingest_file(
                file_path="/path/to/your/icsr_report.xml",
                format_hint="E2B_R3"  # Optional
            )

            logger.info(f"Ingestion result: {result}")

            if result["status"] == "success":
                logger.info(f"Successfully ingested report: {result['safety_report_id']}")
                logger.info(f"Report ID: {result['report_id']}")
                logger.info(f"Regulator: {result['regulator']}")
            elif result["status"] == "duplicate":
                logger.warning(f"File already ingested: {result['safety_report_id']}")

        except Exception as e:
            logger.error(f"Ingestion failed: {str(e)}", exc_info=True)


def example_ingest_s3_file():
    """Example: Ingest a file from AWS S3."""
    settings = get_settings()

    # Initialize database
    init_db(settings.database_url)

    # Ingest file from S3
    with get_db_session() as db:
        service = IngestionService(db)

        try:
            result = service.ingest_file(
                file_path="s3://my-bucket/icsr-reports/report_001.xml",
                format_hint=None  # Auto-detect format
            )

            logger.info(f"S3 ingestion result: {result}")

        except Exception as e:
            logger.error(f"S3 ingestion failed: {str(e)}", exc_info=True)


def example_query_reports():
    """Example: Query ingested reports."""
    from src.database.models import ICSRReport, Patient, AdverseEvent
    from src.database import init_db, get_db_session
    from src.config import get_settings

    settings = get_settings()
    init_db(settings.database_url)

    with get_db_session() as db:
        # Get all reports
        reports = db.query(ICSRReport).limit(10).all()

        logger.info(f"Found {len(reports)} reports")

        for report in reports:
            logger.info(f"Report: {report.safety_report_id}")
            logger.info(f"  Format: {report.report_format}")
            logger.info(f"  Regulator: {report.regulator_name}")
            logger.info(f"  Serious: {report.serious}")

            # Get patients for this report
            patients = db.query(Patient).filter_by(icsr_report_id=report.id).all()
            logger.info(f"  Patients: {len(patients)}")

            for patient in patients:
                # Get adverse events
                events = db.query(AdverseEvent).filter_by(patient_id=patient.id).all()
                logger.info(f"    Events: {len(events)}")

                for event in events:
                    logger.info(f"      - {event.reaction_term} (Serious: {event.serious})")


def example_api_usage():
    """Example: Using the REST API with requests."""
    import requests

    # Assuming API is running on localhost:8000
    base_url = "http://localhost:8000"

    # Ingest a file
    response = requests.post(
        f"{base_url}/api/v1/ingest",
        json={
            "file_path": "/path/to/icsr_report.xml",
            "format_hint": "E2B_R3"
        }
    )

    if response.status_code == 201:
        result = response.json()
        logger.info(f"Ingested successfully: {result}")

        # Get the report
        report_id = result["report_id"]
        report_response = requests.get(f"{base_url}/api/v1/reports/{report_id}")

        if report_response.status_code == 200:
            report_data = report_response.json()
            logger.info(f"Report details: {report_data}")

    # List all reports
    list_response = requests.get(
        f"{base_url}/api/v1/reports",
        params={"limit": 10, "offset": 0, "regulator": "FDA"}
    )

    if list_response.status_code == 200:
        reports = list_response.json()
        logger.info(f"Found {reports['total']} reports")


if __name__ == "__main__":
    logger.info("ICSR Ingestion System - Example Usage")
    logger.info("=" * 50)

    # Uncomment the example you want to run:

    # example_ingest_local_file()
    # example_ingest_s3_file()
    # example_query_reports()
    # example_api_usage()

    logger.info("Example completed. Uncomment functions to run examples.")
