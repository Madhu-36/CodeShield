# ADR: Entropy Warden High-Entropy Secret Scanner

## Status
Accepted

## Context
Static regex prefix scanners (`AKIA`, `ghp_`, `sk-`) cannot detect unlabelled vendor secrets, base64-encoded credentials, or high-entropy API keys that lack standard prefixes.

## Decision
Add `entropy_warden` to compute per-character Shannon entropy over tokens `>= 20` chars cleanly after prefixed DLP scanning, masking tokens at `>= 4.3` bits/char with `[REDACTED:HIGH_ENTROPY]` while sparing URLs, Windows paths, and lowercase hex SHA-256 digests (`<= 4.0` bits/char).
