"""Base parser for ICSR XML documents."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional
from lxml import etree


class BaseParser(ABC):
    """Base parser for ICSR XML documents."""

    def __init__(self, xml_content: str):
        """Initialize parser with XML content."""
        self.xml_content = xml_content
        self.root: Optional[etree._Element] = None
        self.namespaces: Dict[str, str] = {}

    def parse(self) -> Dict[str, Any]:
        """Parse XML content and return structured data."""
        self.root = etree.fromstring(self.xml_content.encode("utf-8"))
        self._extract_namespaces()
        return self._parse_content()

    def _extract_namespaces(self) -> None:
        """Extract namespaces from XML root."""
        self.namespaces = self.root.nsmap if self.root is not None else {}
        # Remove None key if present (default namespace)
        if None in self.namespaces:
            self.namespaces["default"] = self.namespaces.pop(None)

    @abstractmethod
    def _parse_content(self) -> Dict[str, Any]:
        """Parse XML content to structured data. To be implemented by subclasses."""
        pass

    def get_text(self, element: Optional[etree._Element], xpath: str, default: str = "") -> str:
        """Get text from XPath expression."""
        if element is None:
            return default
        result = element.xpath(xpath, namespaces=self.namespaces)
        if result and isinstance(result[0], (str, etree._Element)):
            return result[0].text if isinstance(result[0], etree._Element) else result[0]
        return default

    def get_element(self, element: Optional[etree._Element], xpath: str) -> Optional[etree._Element]:
        """Get first element from XPath expression."""
        if element is None:
            return None
        result = element.xpath(xpath, namespaces=self.namespaces)
        return result[0] if result and isinstance(result[0], etree._Element) else None

    def get_elements(self, element: Optional[etree._Element], xpath: str) -> list:
        """Get all elements from XPath expression."""
        if element is None:
            return []
        result = element.xpath(xpath, namespaces=self.namespaces)
        return [r for r in result if isinstance(r, etree._Element)]

    def parse_date(self, date_str: str, date_format: str = "%Y%m%d") -> Optional[datetime]:
        """Parse date string to datetime object."""
        if not date_str:
            return None
        try:
            # Try common formats
            formats = ["%Y%m%d", "%Y-%m-%d", "%d-%b-%Y", "%Y%m%d%H%M%S"]
            if date_format:
                formats.insert(0, date_format)

            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
            return None
        except Exception:
            return None

    def parse_numeric(self, value: str) -> Optional[float]:
        """Parse numeric value."""
        if not value:
            return None
        try:
            return float(value)
        except ValueError:
            return None

    def parse_boolean(self, value: str) -> Optional[bool]:
        """Parse boolean value."""
        if not value:
            return None
        value_lower = value.lower()
        if value_lower in ("true", "1", "yes", "y"):
            return True
        elif value_lower in ("false", "0", "no", "n"):
            return False
        return None
