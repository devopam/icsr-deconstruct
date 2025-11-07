"""HL7 format parser for ICSR reports."""

from typing import Any, Dict, List, Optional
from lxml import etree

from .base import BaseParser


class HL7Parser(BaseParser):
    """Parser for HL7 format ICSR reports."""

    def _parse_content(self) -> Dict[str, Any]:
        """Parse HL7 XML content."""
        if self.root is None:
            raise ValueError("XML not loaded")

        # HL7 typically uses different structure than E2B R3
        # This parser handles HL7v3 Clinical Document Architecture (CDA) format

        data = {
            "report": self._parse_report_header(),
            "patients": self._parse_patients(),
            "reporters": self._parse_reporters(),
            "narratives": self._parse_narratives(),
            "regulator_extensions": {},
        }

        return data

    def _parse_report_header(self) -> Dict[str, Any]:
        """Parse HL7 report header."""
        report_data = {}

        # Document ID
        id_elem = self.get_element(self.root, ".//id")
        if id_elem is not None:
            report_data["safety_report_id"] = id_elem.get("extension", "")
            report_data["safety_report_version"] = id_elem.get("root", "")

        # Report format
        report_data["report_format"] = "HL7"

        # Code element for report type
        code_elem = self.get_element(self.root, ".//code")
        if code_elem is not None:
            report_data["report_type"] = code_elem.get("displayName", "")

        # Effective time (receipt date)
        effective_time = self.get_element(self.root, ".//effectiveTime")
        if effective_time is not None:
            time_value = effective_time.get("value", "")
            report_data["receipt_date"] = self.parse_date(time_value)

        # Author (sender)
        author_elem = self.get_element(self.root, ".//author/assignedAuthor/representedOrganization")
        if author_elem:
            org_name = self.get_text(author_elem, ".//name/text()")
            report_data["sender_organization"] = org_name

        # Custodian (receiver)
        custodian_elem = self.get_element(
            self.root, ".//custodian/assignedCustodian/representedCustodianOrganization"
        )
        if custodian_elem:
            org_name = self.get_text(custodian_elem, ".//name/text()")
            report_data["receiver_organization"] = org_name

        return report_data

    def _parse_patients(self) -> List[Dict[str, Any]]:
        """Parse patient information from HL7 document."""
        patients = []

        # Find recordTarget (patient) section
        patient_elem = self.get_element(self.root, ".//recordTarget/patientRole")
        if not patient_elem:
            return patients

        patient_data = {}

        # Patient demographics
        patient_section = self.get_element(patient_elem, ".//patient")
        if patient_section:
            # Name
            name_elem = self.get_element(patient_section, ".//name")
            if name_elem:
                given = self.get_text(name_elem, ".//given/text()")
                family = self.get_text(name_elem, ".//family/text()")
                if given or family:
                    patient_data["patient_initials"] = f"{given[0] if given else ''}{family[0] if family else ''}"

            # Birth date
            birth_time = self.get_element(patient_section, ".//birthTime")
            if birth_time is not None:
                birth_value = birth_time.get("value", "")
                patient_data["date_of_birth"] = self.parse_date(birth_value)

            # Gender
            gender_elem = self.get_element(patient_section, ".//administrativeGenderCode")
            if gender_elem is not None:
                gender_code = gender_elem.get("code", "")
                gender_map = {"M": "Male", "F": "Female", "UN": "Unknown"}
                patient_data["sex"] = gender_map.get(gender_code, "Unknown")

        # Parse structured body for events, drugs, etc.
        structured_body = self.get_element(self.root, ".//structuredBody")
        if structured_body:
            patient_data["adverse_events"] = self._parse_hl7_adverse_events(structured_body)
            patient_data["products"] = self._parse_hl7_products(structured_body)
            patient_data["medical_histories"] = self._parse_hl7_medical_history(structured_body)
            patient_data["laboratory_tests"] = self._parse_hl7_laboratory_tests(structured_body)

        patients.append(patient_data)
        return patients

    def _parse_hl7_adverse_events(self, body_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse adverse events from HL7 structured body."""
        events = []

        # Find components related to adverse events
        # HL7 CDA uses sections with specific template IDs for adverse events
        event_sections = self.get_elements(
            body_elem,
            ".//component/section[code[@code='10164-2' or @displayName='History of Present Illness']]"
        )

        for section in event_sections:
            # Parse observations within the section
            observations = self.get_elements(section, ".//entry/observation")

            for obs in observations:
                event_data = {}

                # Value element contains the reaction
                value_elem = self.get_element(obs, ".//value")
                if value_elem is not None:
                    event_data["reaction_term"] = value_elem.get("displayName", "")
                    event_data["reaction_meddra_code"] = value_elem.get("code", "")

                # Effective time for event dates
                effective_time = self.get_element(obs, ".//effectiveTime/low")
                if effective_time is not None:
                    start_value = effective_time.get("value", "")
                    event_data["start_date"] = self.parse_date(start_value)

                effective_end = self.get_element(obs, ".//effectiveTime/high")
                if effective_end is not None:
                    end_value = effective_end.get("value", "")
                    event_data["end_date"] = self.parse_date(end_value)

                if event_data.get("reaction_term"):
                    events.append(event_data)

        return events

    def _parse_hl7_products(self, body_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse medications/products from HL7 structured body."""
        products = []

        # Find medication sections
        med_sections = self.get_elements(
            body_elem,
            ".//component/section[code[@code='10160-0' or @displayName='History of Medication Use']]"
        )

        for section in med_sections:
            # Parse substance administrations
            substanceAdmins = self.get_elements(section, ".//entry/substanceAdministration")

            for admin in substanceAdmins:
                product_data = {}

                # Consumable (the drug/product)
                consumable = self.get_element(admin, ".//consumable/manufacturedProduct/manufacturedMaterial")
                if consumable:
                    code_elem = self.get_element(consumable, ".//code")
                    if code_elem is not None:
                        product_data["product_name"] = code_elem.get("displayName", "")
                        product_data["who_drug_code"] = code_elem.get("code", "")

                    # Active ingredient
                    ingredient = self.get_element(consumable, ".//ingredient/ingredientSubstance/code")
                    if ingredient is not None:
                        product_data["active_substance_name"] = ingredient.get("displayName", "")

                # Dosage information
                dose_elem = self.get_element(admin, ".//doseQuantity")
                if dose_elem is not None:
                    dose_value = dose_elem.get("value", "")
                    product_data["dose_amount"] = self.parse_numeric(dose_value)
                    product_data["dose_unit"] = dose_elem.get("unit", "")

                # Route
                route_elem = self.get_element(admin, ".//routeCode")
                if route_elem is not None:
                    product_data["route_of_administration"] = route_elem.get("displayName", "")

                # Effective time (start/end dates)
                effective_time = self.get_element(admin, ".//effectiveTime/low")
                if effective_time is not None:
                    start_value = effective_time.get("value", "")
                    product_data["start_date"] = self.parse_date(start_value)

                effective_end = self.get_element(admin, ".//effectiveTime/high")
                if effective_end is not None:
                    end_value = effective_end.get("value", "")
                    product_data["end_date"] = self.parse_date(end_value)

                # Default characterization (can be enhanced with more parsing)
                product_data["product_characterization"] = "suspect"

                if product_data.get("product_name"):
                    products.append(product_data)

        return products

    def _parse_hl7_medical_history(self, body_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse medical history from HL7 structured body."""
        histories = []

        # Find history sections
        history_sections = self.get_elements(
            body_elem,
            ".//component/section[code[@code='11348-0' or @displayName='History of Past Illness']]"
        )

        for section in history_sections:
            observations = self.get_elements(section, ".//entry/observation")

            for obs in observations:
                history_data = {}

                # Value element contains the condition
                value_elem = self.get_element(obs, ".//value")
                if value_elem is not None:
                    history_data["condition_term"] = value_elem.get("displayName", "")
                    history_data["condition_meddra_code"] = value_elem.get("code", "")

                # Effective time
                effective_time = self.get_element(obs, ".//effectiveTime/low")
                if effective_time is not None:
                    start_value = effective_time.get("value", "")
                    history_data["start_date"] = self.parse_date(start_value)

                if history_data.get("condition_term"):
                    histories.append(history_data)

        return histories

    def _parse_hl7_laboratory_tests(self, body_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse laboratory tests from HL7 structured body."""
        tests = []

        # Find laboratory result sections
        lab_sections = self.get_elements(
            body_elem,
            ".//component/section[code[@code='30954-2' or @displayName='Relevant diagnostic tests/laboratory data']]"
        )

        for section in lab_sections:
            observations = self.get_elements(section, ".//entry/observation")

            for obs in observations:
                test_data = {}

                # Code element contains test name
                code_elem = self.get_element(obs, ".//code")
                if code_elem is not None:
                    test_data["test_name"] = code_elem.get("displayName", "")
                    test_data["test_code"] = code_elem.get("code", "")

                # Value element contains result
                value_elem = self.get_element(obs, ".//value")
                if value_elem is not None:
                    test_data["test_result"] = value_elem.get("value", "")
                    test_data["test_result_unit"] = value_elem.get("unit", "")

                # Effective time
                effective_time = self.get_element(obs, ".//effectiveTime")
                if effective_time is not None:
                    time_value = effective_time.get("value", "")
                    test_data["test_date"] = self.parse_date(time_value)

                if test_data.get("test_name"):
                    tests.append(test_data)

        return tests

    def _parse_reporters(self) -> List[Dict[str, Any]]:
        """Parse reporter information from HL7 document."""
        reporters = []

        # Find author section
        authors = self.get_elements(self.root, ".//author")

        for author in authors:
            reporter_data = {}

            # Assigned author
            assigned_author = self.get_element(author, ".//assignedAuthor")
            if assigned_author:
                # Organization
                org_elem = self.get_element(assigned_author, ".//representedOrganization/name")
                if org_elem is not None:
                    reporter_data["organization"] = org_elem.text

                # Person details
                person = self.get_element(assigned_author, ".//assignedPerson/name")
                if person:
                    reporter_data["given_name"] = self.get_text(person, ".//given/text()")
                    reporter_data["family_name"] = self.get_text(person, ".//family/text()")

                # Address
                addr = self.get_element(assigned_author, ".//addr")
                if addr:
                    reporter_data["city"] = self.get_text(addr, ".//city/text()")
                    reporter_data["state"] = self.get_text(addr, ".//state/text()")
                    reporter_data["country"] = self.get_text(addr, ".//country/text()")
                    reporter_data["postcode"] = self.get_text(addr, ".//postalCode/text()")

                # Telecom
                telecom = self.get_element(assigned_author, ".//telecom[@use='WP']")
                if telecom is not None:
                    reporter_data["telephone"] = telecom.get("value", "")

            if reporter_data:
                reporters.append(reporter_data)

        return reporters

    def _parse_narratives(self) -> List[Dict[str, Any]]:
        """Parse narrative sections from HL7 document."""
        narratives = []

        # Find all section/text elements (narrative blocks in HL7 CDA)
        sections = self.get_elements(self.root, ".//section")

        for section in sections:
            text_elem = self.get_element(section, ".//text")
            if text_elem is not None and text_elem.text:
                # Get section title from code
                code_elem = self.get_element(section, ".//code")
                narrative_type = "case_summary"
                if code_elem is not None:
                    narrative_type = code_elem.get("displayName", "case_summary")

                narratives.append({
                    "narrative_type": narrative_type,
                    "narrative_text": text_elem.text,
                    "language": "en",
                })

        return narratives
