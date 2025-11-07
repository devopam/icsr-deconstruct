"""Tests for parser factory."""

import pytest
from src.parsers import ParserFactory, E2BR3Parser, HL7Parser


def test_detect_e2b_r3_format():
    """Test E2B R3 format detection."""
    xml_content = """<?xml version="1.0"?>
    <ichicsr>
        <safetyreportid>TEST-123</safetyreportid>
    </ichicsr>
    """
    format_type = ParserFactory.detect_format(xml_content)
    assert format_type == "E2B_R3"


def test_detect_hl7_format():
    """Test HL7 format detection."""
    xml_content = """<?xml version="1.0"?>
    <ClinicalDocument xmlns="urn:hl7-org:v3">
        <id extension="TEST-123"/>
    </ClinicalDocument>
    """
    format_type = ParserFactory.detect_format(xml_content)
    assert format_type == "HL7"


def test_create_e2b_r3_parser():
    """Test creating E2B R3 parser."""
    xml_content = """<?xml version="1.0"?>
    <ichicsr>
        <safetyreportid>TEST-123</safetyreportid>
    </ichicsr>
    """
    parser = ParserFactory.create_parser(xml_content)
    assert isinstance(parser, E2BR3Parser)


def test_create_hl7_parser():
    """Test creating HL7 parser."""
    xml_content = """<?xml version="1.0"?>
    <ClinicalDocument xmlns="urn:hl7-org:v3">
        <id extension="TEST-123"/>
    </ClinicalDocument>
    """
    parser = ParserFactory.create_parser(xml_content)
    assert isinstance(parser, HL7Parser)


def test_create_parser_with_hint():
    """Test creating parser with format hint."""
    xml_content = """<?xml version="1.0"?><root></root>"""

    parser = ParserFactory.create_parser(xml_content, format_hint="E2B_R3")
    assert isinstance(parser, E2BR3Parser)

    parser = ParserFactory.create_parser(xml_content, format_hint="HL7")
    assert isinstance(parser, HL7Parser)


def test_invalid_format():
    """Test invalid format handling."""
    xml_content = """<?xml version="1.0"?><root></root>"""

    with pytest.raises(ValueError):
        ParserFactory.create_parser(xml_content, format_hint="INVALID")
