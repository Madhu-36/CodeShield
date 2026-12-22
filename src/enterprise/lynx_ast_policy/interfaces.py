from abc import ABC, abstractmethod
from .models import AstAuditReport


class ILynxAstPolicy(ABC):
    """Contract for structural AST inspection of Python code snippets."""

    @abstractmethod
    def inspect_code(self, source_code: str) -> AstAuditReport:
        """Parse source_code into an AST and return detected dangerous sink findings."""
        raise NotImplementedError
