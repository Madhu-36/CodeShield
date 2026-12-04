# ADR: Veritas Cryptographic Artifact Provenance

## Status
Accepted

## Context
Teams adopting AI code generation need cryptographic proof that build outputs or patched files came from verified sandbox runs rather than post-execution tampering.

## Decision
Implement `veritas_provenance` using SHA-256 subject digests and HMAC-SHA256 canonical statement signing (`hmac.compare_digest` verification) paired with bounded `DigestMemoizer` caching.
