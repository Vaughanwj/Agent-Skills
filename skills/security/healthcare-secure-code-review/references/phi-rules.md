# PHI Rules Reference

## The 18 HIPAA PHI identifiers

Under 45 CFR §164.514(b)(2), the following identifiers must be removed for Safe Harbor de-identification:

1. Names (patient, relatives, employers, household members)
2. Geographic data smaller than state (street address, city, county, ZIP — ZIP codes may be retained only if the geographic unit has population ≥ 20,000)
3. Dates (except year) directly related to an individual: DOB, admission/discharge dates, date of death, age if over 89
4. Phone numbers
5. Fax numbers
6. Email addresses
7. Social Security Numbers
8. Medical record numbers
9. Health plan beneficiary numbers
10. Account numbers
11. Certificate and licence numbers
12. Vehicle identifiers and serial numbers (including licence plates)
13. Device identifiers and serial numbers
14. Web URLs
15. IP addresses
16. Biometric identifiers (fingerprints, voiceprints, retinal scans)
17. Full-face photographs and comparable images
18. Any other unique identifying number, characteristic, or code

---

## Rule catalogue

### Logging rules

**HIPAA-LOG-001** — PHI must never appear in application logs  
Standard: HIPAA Security Rule §164.312(b) (Audit controls)  
Common violations: logging full patient objects, f-strings with PHI fields, ORM model `__repr__` called implicitly  
Pattern to detect: calls to `log.*`, `print`, `console.log`, `logger.*`, structured loggers (`structlog`, `loguru`) where arguments may contain PHI fields (name, dob, ssn, mrn, email, phone, address, zip, ip_address, etc.)

**HIPAA-LOG-002** — Exception messages must not contain PHI  
Standard: §164.312(b)  
Common violations: `raise ValueError(f"Patient {patient.name} not found")`, Sentry exception context containing patient objects  
Pattern to detect: exception constructors and `raise` statements with PHI; Sentry `capture_exception` / `capture_message` with PHI in `extra` or `tags`

**HIPAA-LOG-003** — Telemetry/analytics payloads must not include PHI  
Standard: §164.312(b)  
Affected services: Mixpanel, Amplitude, Segment, Datadog custom metrics, Heap, FullStory  
Pattern to detect: calls to tracking/analytics SDKs where event properties include PHI fields

---

### Encryption rules

**HIPAA-ENC-001** — PHI at rest must be encrypted  
Standard: §164.312(a)(2)(iv) (Encryption and decryption — addressable; industry standard treats it as required)  
Common violations: plaintext database columns for diagnosis, notes, SSN; unencrypted S3 buckets; cleartext flat files  
Pattern to detect: database models/migrations where PHI columns lack encryption annotations; S3 `put_object` without `ServerSideEncryption`; file writes of PHI without encryption wrapper

**HIPAA-ENC-002** — PHI in transit must be encrypted  
Standard: §164.312(e)(2)(ii)  
Common violations: HTTP (not HTTPS) endpoints; plaintext TCP message queues; unencrypted RabbitMQ/Kafka topics carrying PHI  
Pattern to detect: HTTP client calls without TLS; message queue producers without TLS config; `verify=False` on HTTPS calls (defeats TLS)

**HIPAA-ENC-003** — Cryptographic algorithms must be current  
Standard: NIST SP 800-131A Rev 2  
Violations: MD5 or SHA-1 used to hash PHI, ECB cipher mode, DES/3DES, RSA < 2048 bits, hard-coded symmetric keys in source  
Pattern to detect: imports of `md5`, `sha1`; `AES.MODE_ECB`; key literals in code

---

### Access control rules

**HIPAA-AC-001** — PHI endpoints must enforce authentication and authorisation  
Standard: §164.312(a)(1)  
Common violations: missing `@login_required` / `@permission_required` / JWT validation before returning patient records; IDOR (patient ID in URL without ownership check)  
Pattern to detect: view/handler functions returning PHI without an auth decorator or explicit permission check

**HIPAA-AC-002** — PHI access must be audit-logged  
Standard: §164.312(b)  
Common violations: no audit log entry when patient record is read, updated, or exported  
Pattern to detect: data-access functions returning PHI without a corresponding audit log write

**HIPAA-AC-003** — Audit logs must be append-only and tamper-evident  
Standard: §164.312(b), §164.312(c)(1) (Integrity)  
Common violations: audit log table without delete restrictions; audit log stored alongside application logs that can be rotated/deleted  
Pattern to detect: audit table models without row-level delete prevention; audit writes going to the same log sink as application logs

---

### Minimum necessary rules

**HIPAA-MIN-001** — Queries and API responses must return only the fields required  
Standard: §164.502(b) (Minimum necessary)  
Common violations: `SELECT *` on patient tables; serialisers that return full patient objects when only ID + name are needed; full record returned to a role that needs only a subset  
Pattern to detect: `SELECT *` queries on PHI tables; serialisers with `fields = "__all__"` for patient models

**HIPAA-MIN-002** — PHI must not be copied into test data without de-identification  
Standard: §164.502(b); also §164.514 (de-identification)  
Common violations: SQL dump of production patient table used as test fixture; seed scripts pulling from a live database  
Pattern to detect: fixture files containing real name/SSN/DOB patterns; seed scripts connecting to production databases

---

### De-identification rules

**HIPAA-DEID-001** — All 18 identifiers must be removed or generalised  
Standard: §164.514(b)(2)  
Common violations: de-identification pipeline that strips names but not ZIP codes, phone numbers, or device IDs  
Pattern to detect: de-identification functions that do not address all 18 identifier categories

**HIPAA-DEID-002** — Quasi-identifier combinations must not enable re-identification  
Standard: §164.514(b)(1) (Expert determination)  
Common violations: releasing ZIP + DOB + sex together (the Latanya Sweeney combination that identifies 87% of the US population); small-cell problem in aggregate reports  
Pattern to detect: output schemas that include any two of {geographic unit ≤ ZIP-5, date of birth or age, sex} together

**HIPAA-DEID-003** — De-identification must occur before any logging or export  
Standard: §164.514(b); §164.312(b)  
Common violations: logging the pre-de-identified record "for debugging", de-identifying after sending to a message queue  
Pattern to detect: de-identification function called *after* logging or transmission in the code path
