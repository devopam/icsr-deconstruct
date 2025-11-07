"""E2B R3 format parser for ICSR reports."""

from typing import Any, Dict, List, Optional
from lxml import etree

from .base import BaseParser


class E2BR3Parser(BaseParser):
    """Parser for ICH E2B(R3) format ICSR reports."""

    def _parse_content(self) -> Dict[str, Any]:
        """Parse E2B R3 XML content."""
        if self.root is None:
            raise ValueError("XML not loaded")

        # Main report structure
        data = {
            "report": self._parse_report_header(),
            "patients": self._parse_patients(),
            "reporters": self._parse_reporters(),
            "narratives": self._parse_narratives(),
            "regulator_extensions": self._parse_regulator_extensions(),
        }

        return data

    def _parse_report_header(self) -> Dict[str, Any]:
        """Parse main report header information."""
        report_data = {}

        # Safety report ID
        report_data["safety_report_id"] = self.get_text(
            self.root, ".//safetyreportid/text() | .//safetyReportId/text()"
        )

        # Report version
        report_data["safety_report_version"] = self.get_text(
            self.root, ".//safetyreportversion/text() | .//safetyReportVersion/text()"
        )

        # Sender information
        sender = self.get_element(self.root, ".//sender")
        if sender:
            report_data["sender_type"] = self.get_text(sender, ".//sendertype/text()")
            report_data["sender_organization"] = self.get_text(sender, ".//senderorganization/text()")

        # Receiver information
        receiver = self.get_element(self.root, ".//receiver")
        if receiver:
            report_data["receiver_type"] = self.get_text(receiver, ".//receivertype/text()")
            report_data["receiver_organization"] = self.get_text(receiver, ".//receiverorganization/text()")

        # Report type
        report_data["report_type"] = self.get_text(
            self.root, ".//reporttype/text() | .//reportType/text()"
        )

        # Format
        report_data["report_format"] = "E2B_R3"

        # Serious flag
        serious_text = self.get_text(self.root, ".//serious/text()")
        report_data["serious"] = self.parse_boolean(serious_text) or False

        # Seriousness criteria
        seriousness = {}
        seriousness_element = self.get_element(self.root, ".//seriousnessdeath | .//seriousnessDeath")
        if seriousness_element is not None:
            seriousness["death"] = True

        if self.get_element(self.root, ".//seriousnesslifethreatening | .//seriousnessLifeThreatening"):
            seriousness["life_threatening"] = True
        if self.get_element(self.root, ".//seriousnesshospitalization | .//seriousnessHospitalization"):
            seriousness["hospitalization"] = True
        if self.get_element(self.root, ".//seriousnessdisabling | .//seriousnessDisabling"):
            seriousness["disabling"] = True
        if self.get_element(self.root, ".//seriousnesscongenitalanomali | .//seriousnessCongenitalAnomaly"):
            seriousness["congenital_anomaly"] = True
        if self.get_element(self.root, ".//seriousnessother | .//seriousnessOther"):
            seriousness["other"] = True

        if seriousness:
            report_data["seriousness_criteria"] = seriousness

        # Dates
        receipt_date = self.get_text(self.root, ".//receiptdate/text() | .//receiptDate/text()")
        report_data["receipt_date"] = self.parse_date(receipt_date)

        receive_date = self.get_text(self.root, ".//receivedate/text() | .//receiveDate/text()")
        report_data["first_receive_date"] = self.parse_date(receive_date)

        recent_date = self.get_text(self.root, ".//receiptdateformat/text() | .//mostRecentInfoDate/text()")
        report_data["most_recent_info_date"] = self.parse_date(recent_date)

        transmission_date = self.get_text(self.root, ".//transmissiondate/text() | .//transmissionDate/text()")
        report_data["transmission_date"] = self.parse_date(transmission_date)

        # Countries
        report_data["report_source_country"] = self.get_text(
            self.root, ".//primarysourcecountry/text() | .//primarySourceCountry/text()"
        )
        report_data["occurrence_country"] = self.get_text(
            self.root, ".//occurcountry/text() | .//occurCountry/text()"
        )

        return report_data

    def _parse_patients(self) -> List[Dict[str, Any]]:
        """Parse patient information."""
        patients = []
        patient_elements = self.get_elements(self.root, ".//patient")

        for patient_elem in patient_elements:
            patient_data = {}

            # Demographics
            patient_data["patient_initials"] = self.get_text(patient_elem, ".//patientinitial/text()")

            age_text = self.get_text(patient_elem, ".//patientonsetage/text()")
            patient_data["age_at_event"] = self.parse_numeric(age_text)
            patient_data["age_unit"] = self.get_text(patient_elem, ".//patientonsetageunit/text()")

            dob = self.get_text(patient_elem, ".//patientbirthdate/text()")
            patient_data["date_of_birth"] = self.parse_date(dob)

            # Sex
            sex_code = self.get_text(patient_elem, ".//patientsex/text()")
            sex_map = {"1": "Male", "2": "Female", "0": "Unknown"}
            patient_data["sex"] = sex_map.get(sex_code, "Unknown")

            # Weight and height
            weight_text = self.get_text(patient_elem, ".//patientweight/text()")
            patient_data["weight"] = self.parse_numeric(weight_text)

            height_text = self.get_text(patient_elem, ".//patientheight/text()")
            patient_data["height"] = self.parse_numeric(height_text)

            # Death information
            death_date = self.get_text(patient_elem, ".//patientdeathdate/text()")
            patient_data["patient_death_date"] = self.parse_date(death_date)

            autopsy = self.get_text(patient_elem, ".//patientautopsy/text()")
            patient_data["autopsy_performed"] = self.parse_boolean(autopsy)

            # Related data
            patient_data["medical_histories"] = self._parse_medical_history(patient_elem)
            patient_data["adverse_events"] = self._parse_adverse_events(patient_elem)
            patient_data["products"] = self._parse_products(patient_elem)
            patient_data["laboratory_tests"] = self._parse_laboratory_tests(patient_elem)

            patients.append(patient_data)

        return patients

    def _parse_medical_history(self, patient_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse medical history."""
        histories = []
        history_elements = self.get_elements(patient_elem, ".//medicalhistoryepisode")

        for history_elem in history_elements:
            history_data = {}

            # MedDRA coding
            history_data["condition_meddra_code"] = self.get_text(
                history_elem, ".//patientepisodenamemeddraversion/text()"
            )
            history_data["condition_meddra_version"] = self.get_text(
                history_elem, ".//patientepisodenamemeddraversion/text()"
            )
            history_data["condition_term"] = self.get_text(
                history_elem, ".//patientmedicalhistorytext/text()"
            )

            # Dates
            start_date = self.get_text(history_elem, ".//patientmedicalstartdate/text()")
            history_data["start_date"] = self.parse_date(start_date)

            end_date = self.get_text(history_elem, ".//patientmedicalenddate/text()")
            history_data["end_date"] = self.parse_date(end_date)

            continuing = self.get_text(history_elem, ".//patientmedicalcontinue/text()")
            history_data["continuing"] = self.parse_boolean(continuing)

            histories.append(history_data)

        return histories

    def _parse_adverse_events(self, patient_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse adverse events/reactions."""
        events = []
        event_elements = self.get_elements(patient_elem, ".//reaction")

        for event_elem in event_elements:
            event_data = {}

            # MedDRA coding
            event_data["reaction_meddra_code"] = self.get_text(
                event_elem, ".//reactionmeddrallt/text()"
            )
            event_data["reaction_meddra_version"] = self.get_text(
                event_elem, ".//reactionmeddraversionllt/text()"
            )
            event_data["reaction_term"] = self.get_text(
                event_elem, ".//primarysourcereaction/text()"
            )

            # Dates
            start_date = self.get_text(event_elem, ".//reactionstartdate/text()")
            event_data["start_date"] = self.parse_date(start_date)

            end_date = self.get_text(event_elem, ".//reactionenddate/text()")
            event_data["end_date"] = self.parse_date(end_date)

            # Duration
            duration = self.get_text(event_elem, ".//reactionduration/text()")
            event_data["duration"] = self.parse_numeric(duration)
            event_data["duration_unit"] = self.get_text(event_elem, ".//reactiondurationunit/text()")

            # Outcome
            outcome_code = self.get_text(event_elem, ".//reactionoutcome/text()")
            outcome_map = {
                "1": "recovered",
                "2": "recovering",
                "3": "not_recovered",
                "4": "recovered_with_sequelae",
                "5": "fatal",
                "6": "unknown",
            }
            event_data["outcome"] = outcome_map.get(outcome_code, "unknown")

            # Seriousness
            events.append(event_data)

        return events

    def _parse_products(self, patient_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse drug/product information."""
        products = []
        drug_elements = self.get_elements(patient_elem, ".//drug")

        for drug_elem in drug_elements:
            product_data = {}

            # Characterization
            char_code = self.get_text(drug_elem, ".//drugcharacterization/text()")
            char_map = {"1": "suspect", "2": "concomitant", "3": "interacting"}
            product_data["product_characterization"] = char_map.get(char_code, "suspect")

            # Product identification
            product_data["product_name"] = self.get_text(
                drug_elem, ".//medicinalproduct/text()"
            )
            product_data["active_substance_name"] = self.get_text(
                drug_elem, ".//activesubstancename/text()"
            )

            # Dosage
            dosage_text = self.get_text(drug_elem, ".//drugdosagetext/text()")
            product_data["dosage_text"] = dosage_text

            # Structured dose
            dose_elem = self.get_element(drug_elem, ".//drugstructureddosage")
            if dose_elem:
                dose = self.get_text(dose_elem, ".//drugdosageamount/text()")
                product_data["dose_amount"] = self.parse_numeric(dose)
                product_data["dose_unit"] = self.get_text(dose_elem, ".//drugdosageunit/text()")

            # Route and form
            product_data["route_of_administration"] = self.get_text(
                drug_elem, ".//drugadministrationroute/text()"
            )
            product_data["pharmaceutical_form"] = self.get_text(
                drug_elem, ".//drugdosageform/text()"
            )

            # Dates
            start_date = self.get_text(drug_elem, ".//drugstartdate/text()")
            product_data["start_date"] = self.parse_date(start_date)

            end_date = self.get_text(drug_elem, ".//drugenddate/text()")
            product_data["end_date"] = self.parse_date(end_date)

            # Batch
            product_data["batch_lot_number"] = self.get_text(drug_elem, ".//drugbatchnumb/text()")

            # Indication
            product_data["indication_text"] = self.get_text(
                drug_elem, ".//drugindication/text()"
            )

            products.append(product_data)

        return products

    def _parse_laboratory_tests(self, patient_elem: etree._Element) -> List[Dict[str, Any]]:
        """Parse laboratory test results."""
        tests = []
        test_elements = self.get_elements(patient_elem, ".//test")

        for test_elem in test_elements:
            test_data = {}

            test_data["test_name"] = self.get_text(test_elem, ".//testname/text()")
            test_data["test_result"] = self.get_text(test_elem, ".//testresult/text()")
            test_data["test_result_unit"] = self.get_text(test_elem, ".//testunit/text()")

            test_date = self.get_text(test_elem, ".//testdate/text()")
            test_data["test_date"] = self.parse_date(test_date)

            tests.append(test_data)

        return tests

    def _parse_reporters(self) -> List[Dict[str, Any]]:
        """Parse reporter/primary source information."""
        reporters = []
        reporter_elements = self.get_elements(self.root, ".//primarysource")

        for reporter_elem in reporter_elements:
            reporter_data = {}

            # Qualification
            qual_code = self.get_text(reporter_elem, ".//qualification/text()")
            qual_map = {
                "1": "physician",
                "2": "pharmacist",
                "3": "other health professional",
                "4": "lawyer",
                "5": "consumer",
            }
            reporter_data["reporter_type"] = qual_map.get(qual_code, "unknown")
            reporter_data["qualification"] = qual_map.get(qual_code, "unknown")

            # Reporter details
            reporter_data["given_name"] = self.get_text(reporter_elem, ".//reportergivename/text()")
            reporter_data["family_name"] = self.get_text(reporter_elem, ".//reporterfamilyname/text()")
            reporter_data["organization"] = self.get_text(reporter_elem, ".//reporterorganization/text()")
            reporter_data["country"] = self.get_text(reporter_elem, ".//reportercountry/text()")

            # Literature reference
            reporter_data["literature_reference"] = self.get_text(
                reporter_elem, ".//literaturereference/text()"
            )

            reporters.append(reporter_data)

        return reporters

    def _parse_narratives(self) -> List[Dict[str, Any]]:
        """Parse narrative sections."""
        narratives = []

        # Case narrative
        narrative_text = self.get_text(self.root, ".//narrative/narrativeincludeclinical/text()")
        if narrative_text:
            narratives.append({
                "narrative_type": "case_summary",
                "narrative_text": narrative_text,
                "language": "en",
            })

        # Sender comments
        sender_comment = self.get_text(self.root, ".//sendercomment/text()")
        if sender_comment:
            narratives.append({
                "narrative_type": "sender_comment",
                "narrative_text": sender_comment,
                "language": "en",
            })

        return narratives

    def _parse_regulator_extensions(self) -> Dict[str, Any]:
        """Parse regulator-specific extensions."""
        extensions = {}

        # Check for FDA-specific elements
        fda_elements = self.get_element(self.root, ".//fda")
        if fda_elements:
            extensions["fda"] = self._parse_fda_extension(fda_elements)

        # Check for EMA-specific elements
        ema_elements = self.get_element(self.root, ".//ema")
        if ema_elements:
            extensions["ema"] = self._parse_ema_extension(ema_elements)

        return extensions

    def _parse_fda_extension(self, fda_elem: etree._Element) -> Dict[str, Any]:
        """Parse FDA-specific extension data."""
        fda_data = {}

        fda_data["fda_case_number"] = self.get_text(fda_elem, ".//casenumber/text()")
        fda_data["manufacturer_control_number"] = self.get_text(
            fda_elem, ".//manufacturercontrolnumber/text()"
        )

        return fda_data

    def _parse_ema_extension(self, ema_elem: etree._Element) -> Dict[str, Any]:
        """Parse EMA-specific extension data."""
        ema_data = {}

        ema_data["eudravigilance_number"] = self.get_text(
            ema_elem, ".//eudravigilancenumber/text()"
        )
        ema_data["worldwide_unique_case_id"] = self.get_text(
            ema_elem, ".//worldwideuniquecaseid/text()"
        )

        return ema_data
