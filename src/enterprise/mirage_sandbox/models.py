from typing import List, Optional
from pydantic import BaseModel, Field


class OverlayConfig(BaseModel):
    """Guardrails governing virtual batch file modifications before commit to disk."""

    max_files_per_batch: int = Field(default=20, ge=1)
    max_total_bytes: int = Field(default=512_000, ge=128)
    protected_globs: List[str] = Field(
        default_factory=lambda: ["pyproject.toml", ".github/*", "*.lock", ".env*"]
    )


class WriteOperation(BaseModel):
    """Represents a single staged create or overwrite file operation."""

    path: str
    content: str
    previous_sha256: Optional[str] = None


class OverlayPreviewReport(BaseModel):
    """Aggregate write blast-radius summary and guardrail approval verdict."""

    approved: bool
    files_added: int = Field(ge=0)
    files_modified: int = Field(ge=0)
    bytes_delta: int = Field(ge=0)
    blocked_paths: List[str] = Field(default_factory=list)
    reason: str
