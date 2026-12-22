import ast
from typing import Dict, List, Set, Tuple
from .interfaces import ILynxAstPolicy
from .models import AstAuditReport, AstFinding

DANGEROUS_BUILTINS: Set[str] = {"eval", "exec", "__import__", "compile"}
DANGEROUS_DOTTED_CALLS: Dict[str, Tuple[str, str]] = {
    "os.system": ("CRITICAL", "Direct shell invocation via os.system()"),
    "os.popen": ("CRITICAL", "Subshell pipe invocation via os.popen()"),
    "pickle.loads": ("HIGH", "Untrusted deserialization via pickle.loads()"),
    "pickle.load": ("HIGH", "Untrusted deserialization via pickle.load()"),
    "marshal.loads": ("HIGH", "Unsafe bytecode deserialization via marshal.loads()"),
}
SUBPROCESS_METHODS: Set[str] = {"run", "Popen", "call", "check_call", "check_output"}


def _resolve_call_name(node: ast.AST) -> str:
    """Resolve dotted attribute or simple name call target (e.g. os.system)."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return f"{node.value.id}.{node.attr}"
    return ""


def _has_true_shell_kwarg(call: ast.Call) -> bool:
    """Return True if a call explicitly passes keyword argument shell=True."""
    for kw in call.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
            return True
    return False


class LynxAstPolicyService(ILynxAstPolicy):
    """Performs structural AST analysis to identify code-execution sinks in Python code."""

    def inspect_code(self, source_code: str) -> AstAuditReport:
        """Parse Python code into AST and report dangerous calls cleanly."""
        snippet = source_code or ""
        try:
            tree = ast.parse(snippet)
        except SyntaxError as exc:
            return AstAuditReport(
                safe=False,
                parse_error=True,
                findings=[
                    AstFinding(
                        line=max(1, exc.lineno or 1),
                        sink="SyntaxError",
                        severity="HIGH",
                        detail=f"Unparseable Python syntax rejected before execution: {exc.msg}",
                    )
                ],
            )

        findings: List[AstFinding] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            target = _resolve_call_name(node.func)
            line_no = getattr(node, "lineno", 1)

            if target in DANGEROUS_BUILTINS:
                findings.append(
                    AstFinding(
                        line=line_no,
                        sink=target,
                        severity="CRITICAL",
                        detail=f"Dynamic code evaluation/loading sink '{target}()' detected.",
                    )
                )
            elif target in DANGEROUS_DOTTED_CALLS:
                sev, desc = DANGEROUS_DOTTED_CALLS[target]
                findings.append(
                    AstFinding(line=line_no, sink=target, severity=sev, detail=desc)
                )
            elif target.startswith("subprocess.") and target.split(".", 1)[1] in SUBPROCESS_METHODS:
                if _has_true_shell_kwarg(node):
                    findings.append(
                        AstFinding(
                            line=line_no,
                            sink=f"{target}(shell=True)",
                            severity="HIGH",
                            detail=f"Subprocess '{target}' invoked with unsafe shell=True.",
                        )
                    )

        findings.sort(key=lambda item: (item.line, item.sink))
        return AstAuditReport(safe=len(findings) == 0, parse_error=False, findings=findings)
