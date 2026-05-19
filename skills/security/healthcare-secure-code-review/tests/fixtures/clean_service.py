"""
Fixture: clean code — should produce no findings.
Demonstrates correct PHI handling: no PHI in logs, encrypted storage,
proper auth check, audit log, and safe exception messages.
"""
import logging
from functools import wraps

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
        # Safe repr: only non-PHI primary key
        return f"<Patient id={self.id}>"


def require_role(role):
    """Decorator that enforces role-based access before the function runs."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            current_user = get_current_user()
            if role not in current_user.roles:
                raise PermissionError("Insufficient permissions")
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@require_role("clinician")
def get_patient(patient_id: int) -> "Patient":
    patient = db_fetch_patient(patient_id)

    # Safe log: only the opaque ID, no PHI fields
    logger.info("Patient record accessed", extra={"patient_id": patient_id, "user": get_current_user().id})
    write_audit_log(action="READ", resource="Patient", resource_id=patient_id)

    return patient


@require_role("clinician")
def save_diagnosis(patient_id: int, diagnosis: str) -> None:
    patient = db_fetch_patient(patient_id)
    patient.diagnosis = diagnosis

    try:
        db_save(patient)
    except Exception as exc:
        # Safe exception: references only the opaque ID
        raise RuntimeError(f"Failed to save diagnosis for patient_id={patient_id}") from exc

    write_audit_log(action="UPDATE", resource="Patient", resource_id=patient_id, fields=["diagnosis"])


def store_patient_file(patient: "Patient", content: bytes) -> None:
    # Encrypted at rest via the storage layer abstraction
    path = f"patients/{patient.id}/record.bin"
    encrypted = encrypt_aes256_gcm(content, key=get_kms_key())
    encrypted_storage_write(path, encrypted)
    logger.info("Patient file stored", extra={"patient_id": patient.id})


# --- stubs ---

def db_fetch_patient(patient_id: int) -> "Patient":
    return Patient(patient_id, "Jane Doe", "1980-03-15", "123-45-6789", "Type 2 Diabetes", "94103")


def db_save(patient: "Patient") -> None:
    pass


def get_current_user():
    class User:
        id = 42
        roles = {"clinician"}
    return User()


def write_audit_log(**kwargs) -> None:
    pass


def encrypt_aes256_gcm(data: bytes, key: bytes) -> bytes:
    return data  # stub


def get_kms_key() -> bytes:
    return b"\x00" * 32  # stub


def encrypted_storage_write(path: str, data: bytes) -> None:
    pass
