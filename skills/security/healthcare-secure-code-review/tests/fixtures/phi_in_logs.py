"""
Fixture: planted violations — PHI in logs, missing auth, encryption gap.
Expected findings: HIPAA-LOG-001, HIPAA-LOG-002, HIPAA-AC-001, HIPAA-ENC-001
"""
import logging

logger = logging.getLogger(__name__)


class Patient:
    def __init__(self, id, name, dob, ssn, diagnosis, zip_code):
        self.id = id
        self.name = name
        self.dob = dob
        self.ssn = ssn
        self.diagnosis = diagnosis
        self.zip_code = zip_code

    def __repr__(self):
        return f"<Patient id={self.id} name={self.name} ssn={self.ssn}>"


def get_patient(patient_id: int) -> Patient:
    # VIOLATION: no authentication or authorisation check before returning PHI
    patient = db_fetch_patient(patient_id)

    # VIOLATION HIPAA-LOG-001: full patient object written to log (includes name, ssn, dob)
    logger.info(f"Fetched patient: {patient}")

    return patient


def save_diagnosis(patient_id: int, diagnosis: str) -> None:
    patient = db_fetch_patient(patient_id)
    patient.diagnosis = diagnosis

    try:
        db_save(patient)
    except Exception as exc:
        # VIOLATION HIPAA-LOG-002: PHI in exception message
        raise RuntimeError(f"Failed to save diagnosis for patient {patient.name} (SSN: {patient.ssn})") from exc

    # VIOLATION: no audit log entry after modifying PHI


def store_patient_file(patient: Patient, content: bytes) -> None:
    # VIOLATION HIPAA-ENC-001: writing PHI to disk without encryption
    path = f"/data/patients/{patient.id}/record.txt"
    with open(path, "wb") as f:
        f.write(content)


# --- stubs for the fixture to be self-contained ---

def db_fetch_patient(patient_id: int) -> Patient:
    return Patient(patient_id, "Jane Doe", "1980-03-15", "123-45-6789", "Type 2 Diabetes", "94103")


def db_save(patient: Patient) -> None:
    pass
