# ADR: Warden RBAC & Workspace Confinement

## Status
Accepted

## Context
Autonomous coding agents often operate with overly broad filesystem rights, allowing accidental writes to `.env`, `.git/hooks`, or host paths outside the project root via relative traversal (`../../`).

## Decision
Implement `warden_rbac` using canonical `Path.resolve()` and `is_relative_to()` boundary validation combined with fine-grained role capabilities (`reader`, `tester`, `maintainer`).
