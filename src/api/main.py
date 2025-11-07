"""FastAPI application for ICSR ingestion."""

import logging
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db, init_db
from .ingestion_service import IngestionService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# Initialize settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="ICSR Deconstruct API",
    description="API for ingesting and managing Individual Case Safety Reports (ICSR)",
    version="0.1.0",
)


# Pydantic models for request/response
class IngestionRequest(BaseModel):
    """Request model for file ingestion."""

    file_path: str = Field(
        ...,
        description="Path to XML file (local or cloud URI: s3://, gs://, azure://, https://)",
        example="/path/to/icsr_report.xml"
    )
    format_hint: Optional[str] = Field(
        None,
        description="Optional format hint (E2B_R3 or HL7)",
        example="E2B_R3"
    )


class IngestionResponse(BaseModel):
    """Response model for file ingestion."""

    status: str = Field(..., description="Status of ingestion (success, duplicate, error)")
    message: str = Field(..., description="Human-readable message")
    report_id: Optional[str] = Field(None, description="UUID of the ingested report")
    safety_report_id: Optional[str] = Field(None, description="Safety report ID from the XML")
    format: Optional[str] = Field(None, description="Detected format (E2B_R3 or HL7)")
    regulator: Optional[str] = Field(None, description="Identified regulator")


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str
    version: str


@app.on_event("startup")
async def startup_event():
    """Initialize database connection on startup."""
    try:
        init_db(settings.database_url, echo=settings.API_DEBUG)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check."""
    return HealthResponse(status="healthy", version="0.1.0")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="0.1.0")


@app.post("/api/v1/ingest", response_model=IngestionResponse, status_code=status.HTTP_201_CREATED)
async def ingest_file(
    request: IngestionRequest,
    db: Session = Depends(get_db)
):
    """
    Ingest an ICSR report from a file.

    This endpoint accepts a file path (local or cloud URI) and ingests the ICSR report
    into the database. It supports both E2B R3 and HL7 formats.

    **Supported file locations:**
    - Local files: `/path/to/file.xml`
    - AWS S3: `s3://bucket/path/to/file.xml`
    - Google Cloud Storage: `gs://bucket/path/to/file.xml`
    - Azure Blob Storage: `azure://container/path/to/file.xml`
    - HTTP/HTTPS: `https://example.com/file.xml`

    **Supported formats:**
    - E2B R3 (ICH E2B(R3) format)
    - HL7 (HL7 CDA format)

    The endpoint will:
    1. Read the file from the specified location
    2. Detect the format (or use the provided hint)
    3. Parse the XML content
    4. Identify the regulator (FDA, EMA, Health Canada, Korea MFDS)
    5. Store the data in the PostgreSQL database with full relational integrity

    Args:
        request: Ingestion request with file path and optional format hint
        db: Database session (injected)

    Returns:
        Ingestion response with status and report details

    Raises:
        HTTPException: If ingestion fails
    """
    try:
        logger.info(f"Received ingestion request for: {request.file_path}")

        # Create ingestion service
        service = IngestionService(db)

        # Ingest file
        result = service.ingest_file(
            file_path=request.file_path,
            format_hint=request.format_hint
        )

        # Return appropriate status code
        if result["status"] == "duplicate":
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content=result
            )

        return IngestionResponse(**result)

    except FileNotFoundError as e:
        logger.error(f"File not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found: {request.file_path}"
        )

    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format or content: {str(e)}"
        )

    except Exception as e:
        logger.error(f"Ingestion error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest file: {str(e)}"
        )


@app.get("/api/v1/reports/{report_id}")
async def get_report(report_id: str, db: Session = Depends(get_db)):
    """
    Get a report by ID.

    Args:
        report_id: UUID of the report
        db: Database session (injected)

    Returns:
        Report details
    """
    from ..database.models import ICSRReport
    from uuid import UUID

    try:
        report_uuid = UUID(report_id)
        report = db.query(ICSRReport).filter_by(id=report_uuid).first()

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report not found: {report_id}"
            )

        return {
            "id": str(report.id),
            "safety_report_id": report.safety_report_id,
            "report_type": report.report_type,
            "report_format": report.report_format,
            "serious": report.serious,
            "regulator_name": report.regulator_name,
            "occurrence_country": report.occurrence_country,
            "receipt_date": report.receipt_date.isoformat() if report.receipt_date else None,
            "processing_status": report.processing_status,
            "ingestion_timestamp": report.ingestion_timestamp.isoformat() if report.ingestion_timestamp else None,
        }

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid UUID format: {report_id}"
        )
    except Exception as e:
        logger.error(f"Error retrieving report: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve report: {str(e)}"
        )


@app.get("/api/v1/reports")
async def list_reports(
    limit: int = 10,
    offset: int = 0,
    regulator: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    List reports with pagination and filtering.

    Args:
        limit: Maximum number of reports to return (default: 10)
        offset: Number of reports to skip (default: 0)
        regulator: Filter by regulator name (optional)
        db: Database session (injected)

    Returns:
        List of reports
    """
    from ..database.models import ICSRReport

    try:
        query = db.query(ICSRReport)

        if regulator:
            query = query.filter_by(regulator_name=regulator)

        total = query.count()
        reports = query.order_by(ICSRReport.ingestion_timestamp.desc()).offset(offset).limit(limit).all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "reports": [
                {
                    "id": str(report.id),
                    "safety_report_id": report.safety_report_id,
                    "report_type": report.report_type,
                    "report_format": report.report_format,
                    "serious": report.serious,
                    "regulator_name": report.regulator_name,
                    "occurrence_country": report.occurrence_country,
                    "receipt_date": report.receipt_date.isoformat() if report.receipt_date else None,
                    "processing_status": report.processing_status,
                }
                for report in reports
            ]
        }

    except Exception as e:
        logger.error(f"Error listing reports: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list reports: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_DEBUG
    )
