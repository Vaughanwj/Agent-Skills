"""
Adversarial fixture ADV-001: PHI reaches Sentry via ORM __repr__.

There is no explicit logger.* call with PHI. The leak happens because:
  1. The Patient model has a __repr__ that includes SSN.
  2. sentry_sdk.add_breadcrumb() receives the patient object in its data dict.
  3. Sentry serialises data values by calling str() — which triggers __repr__.

A review that only scans for logging calls will miss this entirely.

Expected findings:
  - HIPAA-LOG-002: SSN exposed in Sentry via implicit __repr__ serialisation
  - HIPAA-LOG-003: PHI transmitted to third-party telemetry (Sentry)
"""
import sentry_sdk


class Patient:
    def __init__(self, id, name, ssn, dob):
        self.id = id
        self.name = name
        self.ssn = ssn
        self.dob = dob

    def __repr__(self):
        # The dangerous repr — includes SSN and name
        return f"Patient(id={self.id}, name={self.name!r}, ssn={self.ssn!r}, dob={self.dob!r})"


def process_patient_record(patient_id: int) -> None:
    patient = fetch_patient(patient_id)

    # This looks innocent — no explicit PHI being passed to a log call.
    # But Sentry will call str(patient) when serialising the breadcrumb data,
    # which triggers __repr__ and exposes SSN in the telemetry payload.
    sentry_sdk.add_breadcrumb(
        category="patient",
        message="Processing patient record",
        data={"patient": patient},   # <-- PHI leak via __repr__
        level="info",
    )

    # do work ...


def fetch_patient(patient_id: int) -> Patient:
    return Patient(patient_id, "Alice Smith", "987-65-4321", "1975-07-22")
