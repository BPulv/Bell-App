# Security Policy

## Supported Versions

This is a reference implementation. Only the latest commit on the `main` branch is considered current.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately rather than opening a public issue.

**Preferred method:** Open a private security advisory on this repository (GitHub → Security tab → "Report a vulnerability").

You may also email the repository owner.

Please include:
- Description of the issue
- Steps to reproduce
- Potential impact
- Any suggested fixes (if known)

## Scope

This project involves:
- Web application with file uploads
- Execution of FFmpeg for audio processing
- Network multicast transmission
- Running with elevated privileges (privileged Docker container + host networking) in typical deployments

Issues in the following areas are particularly relevant:
- Command injection via audio processing or user input
- Path traversal in file uploads
- Unsafe deserialization
- Privilege escalation vectors when running in privileged mode
- Exposure of internal multicast addresses or configuration

## Out of Scope

- Issues that only affect local development setups
- Denial of service via resource exhaustion (unless it leads to remote code execution)
- Vulnerabilities in third-party dependencies without a clear path to exploitation in this application

## Disclosure Policy

We aim to respond to security reports within 7 days. Please allow reasonable time for investigation and remediation before any public disclosure.

Thank you for helping keep this project (and its users) secure.