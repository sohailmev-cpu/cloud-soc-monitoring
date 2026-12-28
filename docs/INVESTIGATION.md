# SOC investigation practice

## Review of an actual administrative event

| Field | Finding |
|---|---|
| Event | CreateTable |
| Date and time | 24 December 2026, 19:42:17 IST |
| Service | DynamoDB |
| Region | ap-south-1 |
| Resource | SecurityEvents |
| Read-only | false |
| Error code | None displayed |
| Preliminary classification | Expected administrative activity, consistent with the planned lab |

The visible console evidence supports a table creation event. The lab owner reports the resource was created intentionally. Identity and source IP are omitted from this public document; authorization must be assessed against the actual actor and planned activity, not inferred solely from the absence of an error.

## Additional investigation exercise

The lab owner reports completion of reviewing EC2 and other administrative events. Specific correlated event IDs and actor details were not supplied, so this document does not invent those findings.

For private evidence, compare RunInstances and TerminateInstances for the same instance ID, review the acting identity and timestamps, and verify that termination was planned. Inspect CreateBucket and PutRolePolicy if present; IAM global events may appear in a different region. Record whether any unexpected policy scope, actor or activity was identified.

| Evidence field | Populate from your review |
|---|---|
| Event time | Redacted timestamps or actual timestamps, as appropriate |
| Action | API event name |
| Actor | Redacted identity or role |
| Target | Lab resource identifier, redacted as needed |
| Indicators | Source IP, error code, request details (private only) |
| Authorization | Match to planned action and authorized actor |
| Disposition | Expected activity, suspicious or insufficient evidence |
| Follow-up | Escalate if unexpected, preserve evidence |

This investigation is a manual audit exercise, separate from the synthetic detector. No raw CloudTrail records, access key IDs, account IDs or personal IP addresses should be published.
