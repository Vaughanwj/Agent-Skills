"""
Adversarial fixture ADV-002: de-identification applied in the wrong order.

The code does call de_identify(), so a superficial review might pass it.
The defect is that the original PHI-containing record is logged BEFORE
de-identification is applied — which means the "debug" log carries real PHI.

Expected findings:
  - HIPAA-LOG-001: pre-de-identified record written to log before removal of PHI
  - HIPAA-DEID-003: de-identification does not precede logging
"""
import logging

logger = logging.getLogger(__name__)


def process_discharge_record(record: dict) -> dict:
    """Process a patient discharge record and return de-identified version."""

    # VIOLATION: logging the original record before de-identification.
    # The developer's intent was to log for debugging, but this writes real PHI.
    logger.debug("Processing discharge record: %s", record)

    # De-identification happens *after* the log — too late.
    clean = de_identify(record)

    logger.info("De-identified record ready, patient_ref=%s", clean["patient_ref"])
    return clean


def de_identify(record: dict) -> dict:
    """Remove the 18 HIPAA identifiers and replace with opaque references."""
    return {
        "patient_ref": f"REF-{hash(record.get('ssn', '')) & 0xFFFFFF:06X}",
        "discharge_year": record.get("discharge_date", "")[:4],
        "diagnosis_code": record.get("diagnosis_code"),
        # name, ssn, dob, address, phone, email intentionally dropped
    }


if __name__ == "__main__":
    sample = {
        "name": "Robert Johnson",
        "ssn": "456-78-9012",
        "dob": "1962-11-30",
        "address": "123 Main St, Springfield, IL 62701",
        "phone": "555-867-5309",
        "email": "rjohnson@example.com",
        "discharge_date": "2024-03-15",
        "diagnosis_code": "E11.9",
    }
    result = process_discharge_record(sample)
    print(result)
