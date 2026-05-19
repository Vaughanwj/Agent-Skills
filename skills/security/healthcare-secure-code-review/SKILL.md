---
name: healthcare-secure-code-review
description: >
  Reviews code handling PHI or healthcare data for HIPAA-relevant secure-handling
  defects: PHI in logs/errors/analytics, encryption gaps, access-control failures,
  data-minimisation errors, de-identification correctness. Use whenever reviewing
  a healthcare data pipeline, EHR integration, clinical API, or any code that
  touches patient data — even if the user just asks for a general code review.
---

# Healthcare Secure Code Review

This skill produces a structured security findings report focused on protected health information (PHI) handling. It goes deeper than a generic security review by applying healthcare-specific rules: HIPAA's minimum necessary standard, the 18 PHI identifiers, audit-logging requirements, and common de-identification pitfalls.

Use it for any codebase that processes, stores, transmits, or references patient data — including but not limited to EHR integrations, clinical decision support systems, health data pipelines, telehealth APIs, medical device software, and analytics platforms built on patient records.

## What to look for

Read [references/phi-rules.md](references/phi-rules.md) for the full rule set before beginning. The high-priority defect classes are:

**PHI exposure in non-storage surfaces**
- PHI written to application logs, debug output, or structured logging (e.g. `logger.info(patient)` or f-strings containing PHI fields)
- PHI included in exception messages, stack traces, or error responses returned to clients
- PHI sent to analytics/telemetry services (Mixpanel, Segment, Datadog custom metrics, Sentry breadcrumbs)
- PHI used as cache keys, URL parameters, or HTTP headers

**Encryption and transport**
- PHI stored without encryption at rest (unencrypted database columns, plaintext files, unencrypted S3 objects)
- PHI transmitted over unencrypted channels (HTTP instead of HTTPS, plaintext message queues)
- Weak or deprecated cryptography (MD5/SHA-1 for hashing PHI, ECB mode, hard-coded keys)

**Access control and audit**
- Missing role-based access checks before PHI is returned
- No audit log when PHI is read, modified, or exported
- Audit logs that can be deleted or modified by non-privileged users
- Overly broad queries returning more PHI than the request requires (minimum necessary failure)

**Data minimisation**
- Functions that accept or return full patient records when only one or two fields are needed
- PHI persisted beyond its required retention window
- PHI copied into test fixtures or development databases without de-identification

**De-identification**
- Incomplete removal of the 18 HIPAA identifiers (check [references/phi-rules.md](references/phi-rules.md) for the full list)
- Quasi-identifier combinations that enable re-identification (ZIP + DOB + sex)
- De-identification applied after logging, not before

## Procedure

1. Read [references/phi-rules.md](references/phi-rules.md) to load the full PHI identifier list and rule explanations. You'll refer back to it when citing rules in findings.

2. Scan the code systematically — do not stop at the first finding. Work through these surfaces in order:
   - Logging and error-handling calls
   - Network/HTTP layer (request/response serialisation, headers)
   - Database and storage layer (schema, ORM models, queries)
   - Analytics and telemetry integrations
   - Test and seed data files
   - De-identification or anonymisation utilities

3. For each finding, record: severity, file and line number, the specific rule violated, the exact code fragment, and a concrete remediation. Use `scripts/report_template.md` as your output template.

4. After listing individual findings, write a brief summary section covering the overall risk posture and the two or three highest-priority remediations.

5. If you find no issues in a surface, say so explicitly — "No PHI exposure found in logging layer" is a valid and useful finding.

## Output format

Use this exact structure for the report:

```
# Healthcare Secure Code Review — [filename or component name]
Reviewed by: healthcare-secure-code-review skill
Date: [today's date]

## Summary
[2–4 sentences: overall risk level (Critical / High / Medium / Low / Clean),
 number of findings by severity, top priority action]

## Findings

### [SEVERITY] [Short title]
- **File/line:** `path/to/file.py:42`
- **Rule:** [Rule name from phi-rules.md, e.g. HIPAA-LOG-001]
- **Code:** `logger.info(f"Patient record: {patient}")`
- **Risk:** [Why this is a problem]
- **Remediation:** [Specific fix, ideally with a corrected code snippet]

[repeat for each finding]

## Clean surfaces
[List surfaces where no issues were found]
```

Severity levels: **Critical** (PHI actively leaking in production paths), **High** (likely exposure under realistic conditions), **Medium** (policy gap, not immediately exploitable), **Low** (best-practice deviation, defence-in-depth).

## Non-obvious sinks to check

PHI often reaches unexpected destinations. Pay special attention to:
- Exception tracking services (Sentry, Bugsnag, Rollbar) — check `before_send` hooks and what's attached to exceptions
- Distributed tracing (OpenTelemetry span attributes, Datadog APM custom tags)
- Message queue payloads — even "internal" queues are a HIPAA transmission
- ORM `__repr__` and `__str__` methods on patient models (called implicitly by loggers)
- GraphQL introspection responses that expose field names
- Kubernetes/Docker log aggregators that capture stdout

Read [references/non-obvious-sinks.md](references/non-obvious-sinks.md) for a more complete catalogue with examples.
