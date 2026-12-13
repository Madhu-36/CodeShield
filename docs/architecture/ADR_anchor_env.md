# ADR: Anchor Env Runtime & Linker Hijack Protection

## Status
Accepted

## Context
Even read-only commands can execute arbitrary native code if invoked with attacker-controlled inline linker/interpreter variables (`LD_PRELOAD=...`, `DYLD_INSERT_LIBRARIES=...`, `BASH_ENV=...`, `PYTHONINSPECT=1`).

## Decision
Introduce `anchor_env` to snapshot SHA-256 digests of protected environment variables (without storing secrets) and detect dangerous dynamic-linker or shell hook assignments inside proposed terminal commands.
