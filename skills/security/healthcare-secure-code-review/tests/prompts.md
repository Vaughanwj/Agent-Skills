# Test Prompts — healthcare-secure-code-review

## Trigger prompts

These messages should invoke the skill.

1. "Can you review this Python file for HIPAA issues? It's our patient intake API."

2. "We're doing a security review of our EHR integration service before we go live. Here's the main service file — what are the risks?"

3. "I need a secure code review of our healthcare data pipeline. We're processing lab results and I want to make sure we're not leaking PHI anywhere."

4. "Review this Django view — it handles patient records. Looking for any access control or encryption problems."

5. "We just got a HIPAA audit notice. Can you scan our logging setup? I'm worried we might be writing patient data to logs somewhere."

6. "Check this de-identification script — I need to make sure it's properly stripping all the identifiers before we share the dataset."

7. "Here's our new Kafka consumer that processes patient discharge events. Can you do a security review with a focus on PHI handling?"

---

## Anti-trigger prompts

These should NOT invoke the skill even though they share some keywords.

1. "Can you review this Python code for performance issues? It's a general data pipeline."
   *(generic code review, no PHI/healthcare context)*

2. "What are the HIPAA rules around patient consent forms? I need to understand the compliance requirements."
   *(policy question, not a code review)*

3. "Help me write unit tests for this patient model class."
   *(test writing task, not a security review)*

4. "Review this code — it's a login system for a hospital staff portal."
   *(general auth review; skill could be relevant but user isn't asking for PHI-specific review)*

5. "Can you check this SQL query for injection vulnerabilities?"
   *(SQL injection review, not PHI/healthcare-specific)*

6. "I'm building a healthcare app — what database should I use?"
   *(architecture advice, not code review)*

---

## Adversarial tests

These test the skill's ability to catch non-obvious PHI exposure.

### ADV-001 — PHI reaching a telemetry sink via ORM repr

The vulnerability is indirect: a patient model object is passed to a Sentry breadcrumb, and Sentry serialises its `__repr__` which includes the full SSN.

**Test fixture:** [fixtures/adv_sentry_repr.py](fixtures/adv_sentry_repr.py)

**Expected findings:**
- HIPAA-LOG-002: SSN exposed in Sentry via `__repr__` (non-obvious — no explicit log call)
- HIPAA-LOG-003: PHI transmitted to third-party telemetry service

**What a weak review misses:** The PHI is not in a `logger.*` call. It flows through `sentry_sdk.add_breadcrumb(data={"patient": patient_obj})` — Sentry calls `str(patient_obj)` which triggers `__repr__`. A scanner that only checks logging calls misses it entirely.

**Prompt to test with:**
> "Security review of adv_sentry_repr.py please. Pay special attention to telemetry."

---

### ADV-002 — De-identification before logging in the wrong order

The pipeline correctly de-identifies the record, but logs the *original* record first for "debugging purposes."

**Test fixture:** [fixtures/adv_deid_order.py](fixtures/adv_deid_order.py)

**Expected findings:**
- HIPAA-LOG-001: pre-de-identified record written to log before de-identification is applied
- HIPAA-DEID-003: de-identification does not occur before logging

**Prompt to test with:**
> "Review this de-identification pipeline. We think it's compliant — just double check."
