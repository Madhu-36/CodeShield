# ADR: Mirage Virtual Write-Staging Overlay

## Status
Accepted

## Context
Allowing autonomous coding agents to overwrite repository configuration files directly can silently alter CI workflows, dependency lockfiles, or environment configs before human review.

## Decision
Add `mirage_sandbox` to stage proposed file batches in memory, count added/modified files and total byte delta, enforce batch ceilings, and block writes matching protected glob patterns prior to disk application.
