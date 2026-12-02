# ADR: Talon Guard Supply-Chain & Typosquatting Verifier

## Status
Accepted

## Context
Hallucinated package names ("slopsquatting") and single-character typos (`reqeusts`, `pydantlc`) remain one of the most exploited supply-chain vectors when AI coding assistants propose `pip install` or `npm install` commands.

## Decision
Implement `talon_guard` to normalize PyPI and npm specifiers, enforce optional strict pinning, reject explicit blocklists, and flag candidate names within Levenshtein edit distance 1-2 of curated popular registries.
