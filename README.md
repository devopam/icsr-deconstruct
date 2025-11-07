# ICSR Deconstruct

A comprehensive Python-based backend system for ingesting, parsing, and storing Individual Case Safety Reports (ICSR) in a PostgreSQL database with full relational integrity.

## Features

- **Multi-format Support**: Handles both E2B R3 (ICH E2B(R3)) and HL7 CDA formats
- **Cloud & Local Storage**: Seamlessly reads files from local filesystem, AWS S3, Google Cloud Storage, Azure Blob Storage, and HTTP/HTTPS URLs using `smart_open`
- **Regulator-Specific Handling**: Built-in support for FDA, EMA, Health Canada, and Korea MFDS specific tags and extensions
- **Full Relational Integrity**: Comprehensive PostgreSQL schema with foreign keys, constraints, and indexes
- **REST API**: FastAPI-based API for ingesting and querying ICSR reports
- **Automatic Format Detection**: Intelligently detects XML format without manual specification
- **Duplicate Detection**: Uses file checksums to prevent duplicate ingestion
- **Comprehensive Data Model**: Captures patients, adverse events, medications, reporters, lab tests, medical history, and narratives

## Architecture

```
┌─────────────────┐
│  File Sources   │  Local files, S3, GCS, Azure, HTTP(S)
└────────┬────────┘
         │ smart_open
         ▼
┌─────────────────┐
│  FastAPI Layer  │  REST API endpoints
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Ingestion Svc   │  Orchestrates parsing and storage
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│ E2B R3 │ │   HL7    │  XML Parsers
│ Parser │ │  Parser  │
└───┬────┘ └────┬─────┘
    │           │
    └─────┬─────┘
          ▼
┌──────────────────┐
│ Regulator Handler│  FDA, EMA, HC, Korea
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   PostgreSQL DB  │  Relational storage
└──────────────────┘
```

## Prerequisites

- Python 3.8+
- PostgreSQL 12+
- pip or poetry for package management

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd icsr-deconstruct
```

### 2. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL

Create a PostgreSQL database:

```bash
createdb icsr_database
```

### 5. Configure environment variables

Copy the example environment file and update with your settings:

```bash
cp .env.example .env
```

Edit `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=icsr_database
DB_USER=postgres
DB_PASSWORD=your_password

API_HOST=0.0.0.0
API_PORT=8000
API_DEBUG=True
```

### 6. Initialize database schema

```bash
psql -d icsr_database -f database/schema/01_create_tables.sql
psql -d icsr_database -f database/schema/02_functions_triggers.sql
```

Or use Python:

```python
from src.database import init_db, create_tables

init_db()
create_tables()
```

## Usage

### Starting the API Server

```bash
# Using Python
python -m src.api.main

# Or using uvicorn directly
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### API Endpoints

#### Ingest a File

```bash
POST /api/v1/ingest
```

**Request Body:**

```json
{
  "file_path": "/path/to/icsr_report.xml",
  "format_hint": "E2B_R3"  // Optional: E2B_R3 or HL7
}
```

**Supported file paths:**
- Local: `/path/to/file.xml`
- S3: `s3://bucket/path/to/file.xml`
- GCS: `gs://bucket/path/to/file.xml`
- Azure: `azure://container/path/to/file.xml`
- HTTP: `https://example.com/file.xml`

**Response:**

```json
{
  "status": "success",
  "message": "Report ingested successfully",
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "safety_report_id": "US-MANUFACTURER-2024-12345",
  "format": "E2B_R3",
  "regulator": "FDA"
}
```

#### Get Report by ID

```bash
GET /api/v1/reports/{report_id}
```

**Response:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "safety_report_id": "US-MANUFACTURER-2024-12345",
  "report_type": "Spontaneous",
  "report_format": "E2B_R3",
  "serious": true,
  "regulator_name": "FDA",
  "occurrence_country": "USA",
  "receipt_date": "2024-01-15T10:30:00",
  "processing_status": "PROCESSED",
  "ingestion_timestamp": "2024-01-16T14:20:00"
}
```

#### List Reports

```bash
GET /api/v1/reports?limit=10&offset=0&regulator=FDA
```

**Response:**

```json
{
  "total": 42,
  "limit": 10,
  "offset": 0,
  "reports": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "safety_report_id": "US-MANUFACTURER-2024-12345",
      ...
    }
  ]
}
```

### Python API Usage

```python
from src.api.ingestion_service import IngestionService
from src.database import init_db, get_db_session

# Initialize database
init_db()

# Ingest a file
with get_db_session() as db:
    service = IngestionService(db)
    result = service.ingest_file(
        file_path="s3://my-bucket/reports/icsr_001.xml",
        format_hint="E2B_R3"
    )
    print(result)
```

## Database Schema

The system uses a comprehensive PostgreSQL schema with the following main tables:

### Core Tables
- **icsr_report**: Main report information
- **patient**: Patient demographics
- **adverse_event**: Adverse reactions
- **product**: Medications/drugs/devices
- **reporter**: Reporter/primary source information
- **medical_history**: Patient medical history
- **laboratory_test**: Lab test results
- **narrative**: Case narratives and comments

### Regulator Extensions
- **fda_extension**: FDA-specific fields (FAERS)
- **ema_extension**: EMA-specific fields (EudraVigilance)
- **health_canada_extension**: Health Canada-specific fields
- **korea_mfds_extension**: Korea MFDS-specific fields

### Supporting Tables
- **audit_log**: Change tracking

## Supported Formats

### E2B R3 (ICH E2B(R3))

The ICH E2B(R3) format is the international standard for electronic transmission of individual case safety reports. The parser extracts:

- Report identification and metadata
- Patient demographics and characteristics
- Medical history
- Adverse events with MedDRA coding
- Product information (suspect, concomitant, interacting)
- Dosage and administration details
- Reporter information
- Laboratory test results
- Narratives and case summaries

### HL7 CDA

HL7 Clinical Document Architecture format support includes:

- CDA document structure
- Patient demographics
- Clinical sections (history, medications, events, labs)
- Structured and narrative content
- Reporter/author information

## Regulator Support

### FDA (Food and Drug Administration)
- MedWatch form support
- FAERS-specific fields
- FDA case numbers and version tracking

### EMA (European Medicines Agency)
- EudraVigilance integration
- EU-specific identifiers
- Marketing authorization information

### Health Canada
- Canadian case number system
- DIN (Drug Identification Number)
- Domestic/foreign classification

### Korea MFDS (Ministry of Food and Drug Safety)
- MFDS case tracking
- KFDA product codes
- Korean product information

## Cloud Storage Configuration

### AWS S3

```bash
# Set AWS credentials
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret

# Or use AWS CLI configuration
aws configure
```

### Google Cloud Storage

```bash
# Set GCS credentials
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

### Azure Blob Storage

```bash
# Set Azure credentials
export AZURE_STORAGE_CONNECTION_STRING=your_connection_string
```

## Development

### Running Tests

```bash
pytest tests/ -v --cov=src
```

### Code Formatting

```bash
black src/ tests/
flake8 src/ tests/
mypy src/
```

### Database Migrations

The project uses Alembic for database migrations:

```bash
# Create a migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Project Structure

```
icsr-deconstruct/
├── database/
│   ├── schema/
│   │   ├── 01_create_tables.sql
│   │   └── 02_functions_triggers.sql
│   └── migrations/
├── src/
│   ├── api/
│   │   ├── main.py              # FastAPI application
│   │   └── ingestion_service.py # Ingestion orchestration
│   ├── config/
│   │   └── settings.py          # Configuration management
│   ├── database/
│   │   ├── models.py            # SQLAlchemy models
│   │   └── session.py           # Database session management
│   ├── parsers/
│   │   ├── base.py              # Base parser
│   │   ├── e2b_r3_parser.py     # E2B R3 parser
│   │   ├── hl7_parser.py        # HL7 parser
│   │   ├── parser_factory.py    # Parser factory
│   │   └── regulator_handler.py # Regulator-specific handling
│   └── utils/
│       ├── file_handler.py      # File I/O with smart_open
│       └── checksum.py          # File integrity
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

## Error Handling

The system includes comprehensive error handling:

- **File not found**: Returns 404 with clear error message
- **Invalid XML format**: Returns 400 with validation details
- **Duplicate files**: Returns 200 with duplicate notification
- **Database errors**: Automatic rollback and error logging
- **Parsing errors**: Stored in database with error details

## Logging

All operations are logged with appropriate severity levels:

```python
import logging

# Configure logging level
logging.basicConfig(level=logging.INFO)

# Logs are written to stdout by default
# Configure file logging in production
```

## Performance Considerations

- **Connection pooling**: SQLAlchemy connection pool (10 base, 20 max overflow)
- **Bulk operations**: Use bulk insert for multiple reports
- **Indexing**: Comprehensive indexes on foreign keys and search columns
- **File caching**: Smart_open includes built-in caching for remote files

## Security Considerations

- Store database credentials in environment variables
- Use IAM roles for cloud storage access when possible
- Validate XML content before parsing
- Use parameterized queries (SQLAlchemy ORM handles this)
- Implement rate limiting in production
- Use HTTPS for API endpoints

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

[Specify your license here]

## Support

For issues and questions:
- GitHub Issues: [repository-url]/issues
- Documentation: [documentation-url]

## Acknowledgments

- ICH E2B(R3) Implementation Guide
- HL7 International
- FDA, EMA, Health Canada, and Korea MFDS for regulatory standards
