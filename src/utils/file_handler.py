"""File handler using smart_open for cloud and local file access."""

import logging
from typing import Optional

from smart_open import open as smart_open

logger = logging.getLogger(__name__)


class FileHandler:
    """Handler for reading files from local and cloud storage."""

    @staticmethod
    def read_file(file_path: str, encoding: str = "utf-8") -> str:
        """
        Read file content from local or cloud storage.

        Supports:
        - Local files: /path/to/file.xml
        - S3: s3://bucket/path/to/file.xml
        - GCS: gs://bucket/path/to/file.xml
        - Azure: azure://container/path/to/file.xml
        - HTTP/HTTPS: https://example.com/file.xml

        Args:
            file_path: Path to the file (local or cloud URI)
            encoding: File encoding (default: utf-8)

        Returns:
            File content as string

        Raises:
            FileNotFoundError: If file doesn't exist
            IOError: If file cannot be read
        """
        try:
            logger.info(f"Reading file from: {file_path}")

            with smart_open(file_path, "r", encoding=encoding) as f:
                content = f.read()

            logger.info(f"Successfully read {len(content)} characters from {file_path}")
            return content

        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            raise IOError(f"Failed to read file: {str(e)}")

    @staticmethod
    def validate_file_path(file_path: str) -> bool:
        """
        Validate if file path is accessible.

        Args:
            file_path: Path to validate

        Returns:
            True if file is accessible
        """
        try:
            with smart_open(file_path, "r") as f:
                # Try to read first byte
                f.read(1)
            return True
        except Exception:
            return False
