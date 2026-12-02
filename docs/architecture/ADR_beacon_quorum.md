# ADR: Beacon Multi-Device M-of-N Hardware Key Quorum

## Status
Accepted

## Context
Critical Tier 3 commands (such as production force-pushes or schema migrations) benefit from separating single-device authorization from multi-device cryptographic quorum so no single compromised endpoint can bypass CodeShield.

## Decision
Implement `beacon_quorum` requiring M distinct signatures from pre-enrolled trusted hardware keys (`iqoo-npu-key`, `workstation-hw-key`, `lead-approver-key`) bound via SHA-256 digests, TTL expiration, and bounded replay-nonce protection.
