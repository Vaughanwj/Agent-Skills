# Non-Obvious PHI Sinks

This file catalogues destinations where PHI can end up unexpectedly. Check each of these in addition to obvious log calls.

## Exception tracking services

**Sentry / Bugsnag / Rollbar**

These services capture exception context automatically, which can include:
- Local variable values at each stack frame (Sentry's "locals" feature)
- Exception message text
- Custom `extra` / `tags` / `context` attached by application code
- Request body and headers (may include PHI in API payloads)

What to check:
- `sentry_sdk.init()` config — look for `send_default_pii=True` (should be `False`)
- `before_send` hook — must scrub PHI from event dict before transmission
- `capture_exception(exc, extra={...})` and `capture_message` calls where `extra` contains PHI
- `with sentry_sdk.push_scope() as scope: scope.set_extra("patient", patient)`

---

## Distributed tracing

**OpenTelemetry / Datadog APM / Jaeger**

Span attributes and trace tags are transmitted to tracing backends and are often searchable. PHI here violates HIPAA-LOG-003.

What to check:
- `span.set_attribute("patient_id", ...)` — numeric IDs are usually fine; names/DOBs/SSNs are not
- `tracer.start_span(name, attributes={...})` where attributes contain PHI fields
- Auto-instrumented HTTP spans that capture full request/response bodies

---

## ORM `__repr__` and `__str__`

Python ORMs and Django models often have auto-generated or custom `__repr__` methods. When a patient model object appears in a log call or exception, the repr is serialised into the log.

What to check:
```python
# Dangerous: repr includes all fields
class Patient(Base):
    __repr__ = lambda self: f"<Patient id={self.id} name={self.name} ssn={self.ssn}>"

# Also dangerous: logger.debug("Processing %s", patient_obj)
# Python's logging will call str(patient_obj) lazily — still a leak
```

Remediation: override `__repr__` to include only the primary key, or use a `__repr__` that explicitly excludes PHI fields.

---

## Message queues

Even "internal" message queues (RabbitMQ, Kafka, SQS, Azure Service Bus) are covered by HIPAA's transmission security requirements (§164.312(e)) if they carry PHI. Additionally:
- Queue management UIs (RabbitMQ management plugin, Kafka UI) may display message payloads
- Dead-letter queues retain failed messages, sometimes indefinitely
- Consumer error logs may log the raw message body on deserialization failure

What to check:
- TLS configuration on producer connections
- Whether the full patient record is in the message body vs. a non-PHI reference ID
- Error handlers in consumers — do they log `message.body` on failure?

---

## Kubernetes / container log aggregators

Stdout/stderr from containers is captured by log aggregators (Fluentd, Logstash, Vector, CloudWatch Logs, GCP Cloud Logging). Anything printed to stdout — including Django's `runserver` debug output, SQLAlchemy echo, or uncaught exception tracebacks — flows into these systems and potentially into dashboards accessible to ops staff.

What to check:
- `DEBUG = True` in Django settings in any non-development environment
- `SQLALCHEMY_ECHO = True` (logs full SQL including PHI values)
- Uncaught exception handlers that print tracebacks containing patient data

---

## GraphQL

GraphQL introspection exposes field names but not values; however:
- Resolvers for PHI fields may not check authentication
- Batched queries can be used to enumerate patient records (IDOR at the field level)
- `@deprecated` fields may remain accessible and may lack access checks

What to check:
- Resolvers for PHI fields: do they check `info.context.user` permissions?
- Whether introspection is disabled in production (`GRAPHQL_INTROSPECTION_ENABLED = False`)

---

## HTTP request/response logging middleware

Many frameworks have request-logging middleware that captures full request and response bodies for debugging. In healthcare applications, API request bodies often contain PHI.

What to check:
- Django `DEBUG_TOOLBAR` enabled outside local development
- Express `morgan` logger with `:body` token
- FastAPI middleware that logs `request.body()`
- Nginx/ALB access logs that capture query strings (PHI should never be in query strings)

---

## URL parameters and HTTP headers

PHI in URLs ends up in:
- Web server access logs
- Browser history
- Referer headers sent to third-party resources
- CDN and proxy logs

Remediation: PHI identifiers (including patient IDs that could be correlated) should be in POST bodies, never URL parameters. Use opaque session tokens rather than patient identifiers in URLs.
