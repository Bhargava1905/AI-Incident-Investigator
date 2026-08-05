# Security policy

## Reporting a vulnerability

Do not open public issues for suspected vulnerabilities or exposed credentials. Report them
privately to the repository owner and include the affected version, reproduction steps, and
impact. Rotate any credential that may have been disclosed.

## Deployment requirements

- Set `APP_ENV=production`; startup validation then requires `API_KEY`.
- Store `API_KEY` and `OPENAI_API_KEY` in a managed secret store, never in Git or a container
  image.
- Terminate TLS at a trusted ingress/load balancer and restrict `/metrics` and `/docs` at the
  network layer.
- Apply rate limits and request timeouts at the ingress. The API limits declared request bodies
  to 64 KiB, but the proxy must also reject oversized/chunked bodies.
- Run the supplied image as its non-root user with a read-only filesystem and only the Chroma
  volume writable.
- Treat logs, metrics, alerts, and historical incidents as potentially sensitive. Configure
  retention, redaction, and access control before connecting real production systems.
- The LLM prompt treats retrieved evidence as untrusted content, but human approval remains
  mandatory before rollback or remediation. This service never executes remediation actions.

## Supported versions

Security fixes are applied to the latest `main` revision until formal releases are introduced.
