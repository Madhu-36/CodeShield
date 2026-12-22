# ADR: Lynx Structural Python AST Sink Policy

## Status
Accepted

## Context
Adversarial `python -c "..."` one-liners can invoke `eval`, `exec`, `os.system`, `pickle.loads`, or `subprocess.run(..., shell=True)` across expressions where surface shell keyword matching falls short.

## Decision
Add `lynx_ast_policy` using Python's built-in `ast` parser to inspect `ast.Call` nodes structurally and report line-pinned findings cleanly without executing untrusted snippets.
