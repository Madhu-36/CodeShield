# ADR: Obsidian Distributed Execution Mutex & Fencing Tokens

## Status
Accepted

## Context
Parallel AI agent workers executing mutative commands (`pytest`, package installs, git operations) against the same local workspace risk race conditions and lockfile corruption (e.g., `.git/index.lock`).

## Decision
Introduce `obsidian_lock` providing shared (`read`) and exclusive (`write`) resource leases gated by monotonically increasing fencing tokens, TTL auto-eviction, and owner-verified release.
