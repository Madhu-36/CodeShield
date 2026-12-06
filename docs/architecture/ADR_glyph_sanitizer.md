# ADR: Glyph Unicode Sanitizer & Trojan Source Defense

## Status
Accepted

## Context
Adversaries can embed Unicode bidirectional overrides (CVE-2021-42574), invisible zero-width joiners, or mixed Latin/Cyrillic homoglyph identifiers inside PR diffs or prompt snippets to deceive human reviewers and AI policy gates.

## Decision
Add `glyph_sanitizer` to detect and strip BiDi overrides and zero-width characters while flagging mixed-script identifier tokens before AST slicing or execution.
