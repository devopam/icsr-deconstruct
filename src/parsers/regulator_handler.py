"""Handler for regulator-specific ICSR data."""

from typing import Any, Dict, Optional
from lxml import etree


class RegulatorHandler:
    """Handler for regulator-specific extensions and data."""

    @staticmethod
    def identify_regulator(parsed_data: Dict[str, Any]) -> Optional[str]:
        """Identify the regulator from parsed data."""
        report = parsed_data.get("report", {})

        # Check explicit regulator name
        regulator_name = report.get("regulator_name")
        if regulator_name:
            return RegulatorHandler._normalize_regulator_name(regulator_name)

        # Check sender organization
        sender_org = report.get("sender_organization", "").lower()
        if "fda" in sender_org or "food and drug" in sender_org:
            return "FDA"
        elif "ema" in sender_org or "european medicines" in sender_org:
            return "EMA"
        elif "health canada" in sender_org or "santé canada" in sender_org:
            return "HealthCanada"
        elif "mfds" in sender_org or "식품의약품안전처" in sender_org or "kfda" in sender_org:
            return "KoreaMFDS"

        # Check country
        country = report.get("occurrence_country", "")
        country_map = {
            "USA": "FDA",
            "US": "FDA",
            "KR": "KoreaMFDS",
            "KOR": "KoreaMFDS",
            "CA": "HealthCanada",
            "CAN": "HealthCanada",
        }

        if country in country_map:
            return country_map[country]

        # Check for EU countries (EMA)
        eu_countries = [
            "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA",
            "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD",
            "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE"
        ]
        if country in eu_countries:
            return "EMA"

        # Check extensions
        extensions = parsed_data.get("regulator_extensions", {})
        if "fda" in extensions:
            return "FDA"
        elif "ema" in extensions:
            return "EMA"

        return None

    @staticmethod
    def _normalize_regulator_name(name: str) -> str:
        """Normalize regulator name to standard format."""
        name_lower = name.lower()

        if "fda" in name_lower:
            return "FDA"
        elif "ema" in name_lower or "eudra" in name_lower:
            return "EMA"
        elif "health canada" in name_lower or "hc" in name_lower:
            return "HealthCanada"
        elif "mfds" in name_lower or "kfda" in name_lower or "korea" in name_lower:
            return "KoreaMFDS"

        return name

    @staticmethod
    def extract_fda_data(parsed_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract FDA-specific data."""
        extensions = parsed_data.get("regulator_extensions", {})
        fda_data = extensions.get("fda", {})

        if not fda_data:
            # Try to extract from report data
            report = parsed_data.get("report", {})
            if report.get("regulator_name") == "FDA":
                fda_data = {
                    "fda_case_number": report.get("regulator_case_number"),
                    "fda_received_date": report.get("regulator_received_date"),
                }

        return fda_data if fda_data else None

    @staticmethod
    def extract_ema_data(parsed_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract EMA-specific data."""
        extensions = parsed_data.get("regulator_extensions", {})
        ema_data = extensions.get("ema", {})

        if not ema_data:
            # Try to extract from report data
            report = parsed_data.get("report", {})
            if report.get("regulator_name") == "EMA":
                ema_data = {
                    "eudravigilance_number": report.get("regulator_case_number"),
                }

        return ema_data if ema_data else None

    @staticmethod
    def extract_health_canada_data(parsed_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract Health Canada-specific data."""
        extensions = parsed_data.get("regulator_extensions", {})
        hc_data = extensions.get("health_canada", {})

        if not hc_data:
            # Try to extract from report data
            report = parsed_data.get("report", {})
            if report.get("regulator_name") == "HealthCanada":
                hc_data = {
                    "hc_report_number": report.get("regulator_case_number"),
                    "hc_received_date": report.get("regulator_received_date"),
                }

        return hc_data if hc_data else None

    @staticmethod
    def extract_korea_mfds_data(parsed_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract Korea MFDS-specific data."""
        extensions = parsed_data.get("regulator_extensions", {})
        korea_data = extensions.get("korea_mfds", {})

        if not korea_data:
            # Try to extract from report data
            report = parsed_data.get("report", {})
            if report.get("regulator_name") == "KoreaMFDS":
                korea_data = {
                    "mfds_case_number": report.get("regulator_case_number"),
                    "mfds_received_date": report.get("regulator_received_date"),
                }

        return korea_data if korea_data else None

    @staticmethod
    def enrich_with_regulator_data(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich parsed data with regulator-specific information."""
        # Identify regulator
        regulator = RegulatorHandler.identify_regulator(parsed_data)

        if regulator:
            # Update report with regulator name
            if "report" not in parsed_data:
                parsed_data["report"] = {}
            parsed_data["report"]["regulator_name"] = regulator

            # Extract regulator-specific data
            if "regulator_extensions" not in parsed_data:
                parsed_data["regulator_extensions"] = {}

            if regulator == "FDA":
                fda_data = RegulatorHandler.extract_fda_data(parsed_data)
                if fda_data:
                    parsed_data["regulator_extensions"]["fda"] = fda_data

            elif regulator == "EMA":
                ema_data = RegulatorHandler.extract_ema_data(parsed_data)
                if ema_data:
                    parsed_data["regulator_extensions"]["ema"] = ema_data

            elif regulator == "HealthCanada":
                hc_data = RegulatorHandler.extract_health_canada_data(parsed_data)
                if hc_data:
                    parsed_data["regulator_extensions"]["health_canada"] = hc_data

            elif regulator == "KoreaMFDS":
                korea_data = RegulatorHandler.extract_korea_mfds_data(parsed_data)
                if korea_data:
                    parsed_data["regulator_extensions"]["korea_mfds"] = korea_data

        return parsed_data
