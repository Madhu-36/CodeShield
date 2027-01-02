# ADR: Halcyon Deterministic SBOM & SPDX License Policy

## Status
Accepted

## Context
Automated code generation workflows frequently propose new dependencies without tracking transitive license obligations or computing a verifiable Software Bill of Materials (SBOM).

## Decision
Add `halcyon_sbom` using Python stdlib `tomllib` and PEP 508 specifier parsing to inventory dependencies deterministically, compute canonical SHA-256 BOM fingerprints, and flag blocked/copyleft or unverified SPDX licenses cleanly.
