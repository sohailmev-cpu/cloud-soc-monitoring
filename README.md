# Cloud SOC Monitoring Lab

A hands-on AWS training project by **Sohail Mev**, built to practise cloud security, serverless development, security event analysis, access control and SOC investigation workflows.

## Objective

Automatically analyse **synthetic failed-login event summaries**, assign rule-based severity, store results without overwriting existing evidence, and visualize activity in AWS CloudWatch. Separately, investigate real administrative changes in CloudTrail Event history.

## Architecture

```mermaid
flowchart TD
    A[Simulated JSON event] --> B[Private S3 incoming folder]
    B -->|Object-created notification| C[Lambda SecurityEventAnalyzer]
    C -->|Conditional PutItem| D[DynamoDB SecurityEvents]
    C --> E[CloudWatch Logs]
    E --> F[Cloud SOC dashboard]
    G[AWS management activity] --> H[CloudTrail Event history]
    H --> I[Manual audit investigation]
```

CloudTrail investigation is separate from the automated detection pipeline. No CloudTrail events are automatically ingested into this training detector.

## AWS services and controls

| Service | Purpose |
|---|---|
| IAM | Lambda service role, narrow S3 read and DynamoDB write permissions |
| S3 | Private synthetic log storage, public access blocked, SSE-S3 |
| Lambda | Python rule-based analysis and validation |
| DynamoDB | Security event storage with string partition key `event_id` |
| CloudWatch | Logs Insights, severity widget, recent alerts, invocations, errors and duration |
| CloudTrail | Review and correlate actual AWS management actions |
| EC2 | Separate launch, health-check and termination exercise |
| AWS Budgets | Budget alert and credit tracking; not a guaranteed hard spending limit |

## Detection logic

| Failed attempts | Severity | Status |
|---:|---|---|
| 0–4 | LOW | MONITORING |
| 5–9 | MEDIUM | OPEN |
| 10 or more | HIGH | OPEN |

The thresholds are illustrative. This is not an actual brute-force detection rule because the lab inputs are pre-aggregated summaries, without a measured time window, identity correlation or authentication telemetry.

## Implementation

- `src/lambda_function.py` — portfolio reference version, derived from the working console lab; includes environment-variable configuration, stricter input validation and one log message per processed event.
- `iam/` — scoped permission templates (replace placeholders; never commit live identifiers or credentials).
- `samples/` — three fictional event files.
- `tests/` — offline tests using mocked AWS APIs.
- `docs/DEPLOYMENT.md` — manual deployment and cleanup guide.
- `docs/CLOUDWATCH_QUERIES.md` — sample monitoring queries.
- `docs/INVESTIGATION.md` — audit investigation example and evidence checklist.

**Version note:** This reference version has been locally tested with mocks. It contains small refinements over the earlier console code; it has not been remotely deployed or retested by the assistant in the AWS account. The working console lab and this repository should not be represented as byte-for-byte identical until the user verifies deployment.

## Run local unit tests

From the repository root, using Python 3:

```bash
python -m unittest discover -s tests -v
```

The test suite mocks AWS clients, so no AWS account, credentials or network access is needed.

## Lab validation

Reported by the lab owner:

- EC2 launched, passed three health checks and was terminated.
- S3 unsigned object access returned AccessDenied.
- DynamoDB table created and records retrieved using PartiQL.
- Lambda detected high, medium and low severity from synthetic test inputs.
- Duplicate and negative-value tests behaved as expected.
- S3 upload triggered automatic Lambda processing and the result was retrieved from DynamoDB.
- CloudWatch dashboard widgets configured.
- CloudTrail CreateTable event reviewed and additional administrative investigations completed.

Screenshots and live account identifiers are intentionally excluded from this public-ready package. The results above describe console exercises reported or shown in the learning conversation; they are not a statement of a production security assessment.

## Limitations and next improvements

- Synthetic data only; no SIEM integration or real attack detection.
- S3 notifications are at least once; conditional writes prevent overwrites, but differing payloads with the same event ID are treated as duplicates.
- No dead-letter queue, automated alert notification, authorization workflow or high-volume load testing yet.
- CloudWatch severity widget counts successful log messages, not a definitive count of unique incidents.
- Validation failures return an application-level result rather than raising a Lambda runtime error.
- Free Plan may expire or credits may be exhausted. Export evidence, set short log retention and clean up resources when not needed.
