# ADR: Kestrel Outbound Network Egress & SSRF Firewall

## Status
Accepted

## Context
Autonomous coding agents executing terminal tools or fetching external assets can be coerced via prompt injection into issuing Server-Side Request Forgery (SSRF) requests toward cloud metadata endpoints (`169.254.169.254`), localhost services, or unsupported URI schemes (`file://`).

## Decision
Introduce `kestrel_egress` to parse outbound targets deterministically using `urllib.parse` and `ipaddress`, rejecting non-public CIDR literals, disallowed URI schemes, and denylisted hosts prior to sandboxed execution.
