# ADR: Quota Governor Runaway Agent Rate Limiting

## Status
Accepted

## Context
Autonomous coding agents stuck in retry loops can spam hundreds of sandboxed or API actions per minute, exhausting local CPU/battery on edge workstations and inflating telemetry logs.

## Decision
Add `quota_governor` implementing deterministic per-principal token buckets with configurable burst capacity, refill rate, retry-after calculation, and bounded LRU session storage.
