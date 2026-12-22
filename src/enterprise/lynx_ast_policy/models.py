from typing import List
from pydantic import BaseModel, Field


class AstFinding(BaseModel):
    """Describes an unsafe Python AST node call detected in analyzed source."""

    line: int = Field(ge=1)
    sink: str
    severity: str
    detail: str


class AstAuditReport(BaseModel):
    """Aggregate Python AST structural safety verdict."""

    safe: bool
    parse_error: bool = False
    findings: List[AstFinding] = Field(default_factory=list)
