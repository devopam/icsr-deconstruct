"""Tests for regulator handler."""

import pytest
from src.parsers.regulator_handler import RegulatorHandler


def test_identify_fda_from_country():
    """Test FDA identification from country."""
    parsed_data = {
        "report": {
            "occurrence_country": "USA"
        }
    }
    regulator = RegulatorHandler.identify_regulator(parsed_data)
    assert regulator == "FDA"


def test_identify_ema_from_country():
    """Test EMA identification from EU country."""
    parsed_data = {
        "report": {
            "occurrence_country": "DEU"  # Germany
        }
    }
    regulator = RegulatorHandler.identify_regulator(parsed_data)
    assert regulator == "EMA"


def test_identify_health_canada():
    """Test Health Canada identification."""
    parsed_data = {
        "report": {
            "occurrence_country": "CAN"
        }
    }
    regulator = RegulatorHandler.identify_regulator(parsed_data)
    assert regulator == "HealthCanada"


def test_identify_korea_mfds():
    """Test Korea MFDS identification."""
    parsed_data = {
        "report": {
            "occurrence_country": "KOR"
        }
    }
    regulator = RegulatorHandler.identify_regulator(parsed_data)
    assert regulator == "KoreaMFDS"


def test_enrich_with_regulator_data():
    """Test enriching data with regulator information."""
    parsed_data = {
        "report": {
            "occurrence_country": "USA",
            "regulator_case_number": "FDA-2024-12345"
        }
    }

    enriched = RegulatorHandler.enrich_with_regulator_data(parsed_data)

    assert enriched["report"]["regulator_name"] == "FDA"
    assert "fda" in enriched["regulator_extensions"]
    assert enriched["regulator_extensions"]["fda"]["fda_case_number"] == "FDA-2024-12345"
