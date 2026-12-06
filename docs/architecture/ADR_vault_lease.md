# ADR: Vault Lease JIT Ephemeral Privilege Elevation

## Status
Accepted

## Context
Granting standing Tier 2/Tier 3 privileges to long-running AI agent sessions increases the blast radius if an agent is hijacked mid-session.

## Decision
Implement `vault_lease` to dispense strictly time-boxed, scope-bound leases that cap maximum TTL, enforce concurrency quotas, and automatically expire or support instant revocation via phone or CLI triggers.
