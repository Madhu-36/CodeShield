# ADR: Meridian Clock Anti-Rollback & Skew Validator

## Status
Accepted

## Context
Hardware-signed authorization tickets (NPU / Voice Biometric) must remain protected against clock-skew tampering, future-dated pre-signed replay payloads, and counter rollbacks if system time drifts.

## Decision
Introduce `meridian_clock` enforcing symmetric skew tolerances (`max_past_skew_seconds`, `max_future_skew_seconds`) alongside strictly increasing per-device monotonic sequence numbers.
