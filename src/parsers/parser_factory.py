"""Factory for creating appropriate parser based on XML format."""

from typing import Optional
from lxml import etree

from .base import BaseParser
from .e2b_r3_parser import E2BR3Parser
from .hl7_parser import HL7Parser


class ParserFactory:
    """Factory for creating XML parsers."""

    @staticmethod
    def detect_format(xml_content: str) -> str:
        """Detect the format of the XML document."""
        try:
            root = etree.fromstring(xml_content.encode("utf-8"))

            # Check for E2B R3 indicators
            if root.tag.lower().find("ichicsr") != -1:
                return "E2B_R3"

            # Check for specific E2B R3 elements
            namespaces = root.nsmap
            if any("ich" in ns.lower() for ns in namespaces.values() if ns):
                return "E2B_R3"

            # Check for HL7 CDA indicators
            if root.tag.endswith("ClinicalDocument"):
                return "HL7"

            # Check for HL7 namespace
            if any("hl7" in ns.lower() for ns in namespaces.values() if ns):
                return "HL7"

            # Check for common E2B R3 elements
            if root.find(".//safetyreportid") is not None or root.find(".//safetyReportId") is not None:
                return "E2B_R3"

            # Default to E2B R3 if uncertain
            return "E2B_R3"

        except Exception as e:
            raise ValueError(f"Unable to detect XML format: {str(e)}")

    @staticmethod
    def create_parser(xml_content: str, format_hint: Optional[str] = None) -> BaseParser:
        """Create appropriate parser based on XML format."""
        if format_hint:
            format_type = format_hint.upper()
        else:
            format_type = ParserFactory.detect_format(xml_content)

        if format_type == "E2B_R3":
            return E2BR3Parser(xml_content)
        elif format_type == "HL7":
            return HL7Parser(xml_content)
        else:
            raise ValueError(f"Unsupported format: {format_type}")
