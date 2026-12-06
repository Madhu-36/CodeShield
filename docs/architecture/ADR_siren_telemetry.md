# ADR: Siren Sliding-Window Telemetry & Auto-Lockdown

## Status
Accepted

## Context
Isolated single-event blocks do not surface coordinated multi-vector probing (such as repeated SSRF attempts followed by typosquatted installs and Tier 3 rejections).

## Decision
Add `siren_telemetry` to aggregate weighted security events across a sliding time window, suppress duplicate notification floods via `AlertCooldownCache`, and transition workstation posture automatically from `NOMINAL` -> `ELEVATED` -> `LOCKDOWN`.
