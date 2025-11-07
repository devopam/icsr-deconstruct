#!/usr/bin/env python
"""Database setup script."""

import sys
import logging
from pathlib import Path

from src.config import get_settings
from src.database import init_db, create_tables

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def setup_database():
    """Set up the database schema."""
    try:
        settings = get_settings()

        logger.info("Initializing database connection...")
        init_db(settings.database_url, echo=True)

        logger.info("Creating database tables...")
        create_tables()

        logger.info("Database setup completed successfully!")
        return True

    except Exception as e:
        logger.error(f"Failed to set up database: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    success = setup_database()
    sys.exit(0 if success else 1)
