# ADR: Phoenix Recovery
Status: Accepted
Context: Provide instant atomic rollback if an autonomous agent executes a faulty write.
Decision: Implement copy-on-write snapshot metadata.
