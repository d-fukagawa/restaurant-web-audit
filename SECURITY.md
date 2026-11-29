# Security policy

This is a public audit toolkit, not a repository for operational findings.

## Reporting
Report suspected vulnerabilities privately through GitHub private vulnerability reporting if enabled. Otherwise request a private contact channel without posting exploit details, credentials, target identifiers or sensitive data publicly.

## Data boundary
Keep real targets, input configuration, credentials, observations and reports in the authorized user's environment. Do not commit them or upload them to public CI. Synthetic fixtures must not be derived from customer records. Public examples use reserved example domains. Deleting a Git commit is not a reliable way to retract disclosed information.

## Design requirements (before enabling network collection)
- Explicit authorization and bounded target scope; passive, read-only collection by default. No authentication or booking interaction in the MVP.
- Validate URLs and all redirect hops; restrict schemes to HTTP(S), reject embedded credentials, and prevent access to loopback, private, link-local, metadata and other non-public destinations (including IPv6 and DNS rebinding). Enforce restrictions at the actual connection and browser subresource boundary, not only input validation.
- Apply request budgets, timeouts, response size limits and concurrency limits; do not bypass access controls or anti-bot measures.
- Treat all collected data as untrusted; no execution of embedded instructions. Isolate any browser runtime and deny access to host secrets.
- Minimize and redact data before storage or logging; exclude raw sensitive responses from reports and telemetry. No external AI submission without explicit authorization.
- CI uses synthetic fixtures, least-privilege permissions, no production credentials, and no privileged workflow execution of untrusted PR code. Pin third-party Actions to reviewed commit SHAs when introduced.

These are requirements, not claims of implemented controls. No network collector is approved by this document.
