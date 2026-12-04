# ADR: Draco Outbound Secret & PII Redaction

## Status
Accepted

## Context
Command outputs and stack traces surfaced to AI assistants or logs may inadvertently contain `.env` secrets, bearer headers, or PEM private key blocks.

## Decision
Add `draco_dlp` to apply deterministic multi-pattern masking (`[REDACTED:<CATEGORY>]`) prior to returning command telemetry across MCP, CLI, or Web Console channels.
