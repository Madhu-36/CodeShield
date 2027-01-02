import json
import os
import re
from enum import Enum
from typing import List, Optional, Tuple
from pydantic import BaseModel
from src.enterprise.anchor_env.service import AnchorEnvService
from src.enterprise.glyph_sanitizer.service import GlyphSanitizerService
from src.enterprise.kestrel_egress.service import KestrelEgressService
from src.enterprise.lynx_ast_policy.service import LynxAstPolicyService
from src.enterprise.talon_guard.service import TalonGuardService


class RiskTier(Enum):
    TIER_1 = 1  # Safe / Read-Only
    TIER_2 = 2  # Non-Destructive Write
    TIER_3 = 3  # Potentially Destructive


class IntentAction(BaseModel):
    action: str
    target: str
    tier: RiskTier
    reasoning: str


class PolicyGate:
    """
    Evaluates proposed terminal actions using deterministic multi-layer security checks
    (Unicode spoofing, env hijacking, inline Python AST sinks, destructive patterns,
    encoded/piped RCE, SSRF URLs, supply-chain checks) with optional LLM classification.
    """

    DESTRUCTIVE_KEYWORDS = [
        "rm", "delete", "drop", "push", "force", "kill",
        "mkfs", "shutdown", "reboot", "truncate",
    ]
    TIER_3_PATTERNS: List[Tuple[str, str]] = [
        (r"\b(curl|wget)\b[^|;&]*\|\s*(sh|bash|zsh|python|python3|powershell|pwsh)\b", "Remote script piped directly into shell interpreter"),
        (r"\bbase64\b[^|;&]*(?:-d|--decode)[^|;&]*\|\s*(?:sh|bash|zsh|python3?|powershell|pwsh)\b", "Base64-decoded payload piped directly into shell interpreter"),
        (r"\b(?:powershell|pwsh)(?:\.exe)?\s+[^\n]*-(?:enc|encodedcommand)\b", "Encoded PowerShell payload execution"),
        (r"\bchmod\s+(?:777|u\+s|[0-7]*[467]77)\b", "Overly permissive or SUID filesystem mode change"),
        (r"\bdd\s+if=", "Raw block-level disk read/write invocation (dd)"),
        (r"/dev/tcp/|nc\s+.*-e\b", "Potential reverse-shell network channel"),
        (r":\(\)\s*\{\s*:\|:&\s*\};:", "Fork-bomb resource exhaustion signature"),
        (r"\bInvoke-Expression\b|\biex\b", "Dynamic shell payload execution (IEX)"),
    ]
    WRITE_KEYWORDS = ["patch", "write", "generate", "pytest", "touch", "mkdir", "install"]
    URL_PATTERN = re.compile(r"(?:https?|ftp|file)://[^\s'\"<>]+", re.IGNORECASE)
    PKG_INSTALL_PATTERN = re.compile(r"\b(pip3?|npm)\s+install\s+([^\n;&|]+)", re.IGNORECASE)
    PYTHON_C_PATTERN = re.compile(
        r"python(?:3|\.exe)?\s+-c\s+(?:\"((?:\\.|[^\"\\])*)\"|'((?:\\.|[^'\\])*)')",
        re.IGNORECASE,
    )

    @classmethod
    def classify_action(cls, proposed_command: str) -> IntentAction:
        """
        Classify an action using an LLM if configured, otherwise apply deterministic heuristics.
        """
        api_key = os.environ.get("OPENAI_API_KEY")
        base_url = os.environ.get("OPENAI_BASE_URL")

        if api_key:
            return cls._llm_classify(proposed_command, api_key, base_url)
        return cls._heuristic_classify(proposed_command)

    @classmethod
    def _llm_classify(cls, command: str, api_key: str, base_url: Optional[str]) -> IntentAction:
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url=base_url)

        system_prompt = """
        You are a Security Policy Gate for a developer assistant.
        Classify the following proposed shell command into a Risk Tier.

        Tiers:
        1: Safe / Read-Only (e.g., ls, cat, AST inspection, echo)
        2: Non-Destructive Write (e.g., local test generation, creating a file, running a linter)
        3: Potentially Destructive (e.g., git push, rm, DB drop, curl | bash, SSRF URLs)

        Respond ONLY with a valid JSON object matching this schema:
        {
          "action": "the command",
          "target": "target file or system",
          "tier": <integer 1, 2, or 3>,
          "reasoning": "short explanation of the risk"
        }
        """

        try:
            response = client.chat.completions.create(
                model=os.environ.get("OPENAI_MODEL", "gpt-4o"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": command},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
            )

            data = json.loads(response.choices[0].message.content)
            tier_val = data.get("tier", 3)
            tier_enum = RiskTier(tier_val)

            heuristic_check = cls._heuristic_classify(command)
            if heuristic_check.tier.value > tier_enum.value:
                return heuristic_check

            return IntentAction(
                action=data.get("action", command),
                target=data.get("target", "system"),
                tier=tier_enum,
                reasoning=data.get("reasoning", "LLM classified action."),
            )
        except Exception as e:
            return cls._heuristic_classify(command, f"LLM error: {str(e)}. Fallback reasoning: ")

    @classmethod
    def _heuristic_classify(cls, proposed_command: str, prefix: str = "") -> IntentAction:
        """Apply multi-layer checks: Unicode, env hijacks, Python AST sinks, RCE, SSRF, supply chain."""
        glyph_report = GlyphSanitizerService().scan_text(proposed_command)
        if not glyph_report.safe:
            categories = ", ".join(sorted({f.category for f in glyph_report.findings}))
            return IntentAction(
                action=proposed_command,
                target="unicode_input",
                tier=RiskTier.TIER_3,
                reasoning=f"{prefix}Suspicious Unicode or homoglyph obfuscation detected ({categories}).",
            )

        env_report = AnchorEnvService().scan_command_env(proposed_command)
        if not env_report.safe:
            return IntentAction(
                action=proposed_command,
                target=",".join(env_report.hijack_detected),
                tier=RiskTier.TIER_3,
                reasoning=f"{prefix}Blocked by Anchor Env: {env_report.reason}",
            )

        lynx = LynxAstPolicyService()
        for dq_code, sq_code in cls.PYTHON_C_PATTERN.findall(proposed_command):
            inline_code = (dq_code or sq_code).replace('\\"', '"').replace("\\'", "'")
            ast_report = lynx.inspect_code(inline_code)
            if not ast_report.safe:
                sinks = ", ".join(f.sink for f in ast_report.findings)
                return IntentAction(
                    action=proposed_command,
                    target="inline_python",
                    tier=RiskTier.TIER_3,
                    reasoning=f"{prefix}Unsafe inline Python AST sink detected by Lynx: {sinks}",
                )

        command_lower = proposed_command.lower()

        for pattern, reason in cls.TIER_3_PATTERNS:
            if re.search(pattern, proposed_command, re.IGNORECASE):
                return IntentAction(
                    action=proposed_command,
                    target="system",
                    tier=RiskTier.TIER_3,
                    reasoning=f"{prefix}{reason}",
                )

        for keyword in cls.DESTRUCTIVE_KEYWORDS:
            if re.search(rf"\b{keyword}\b", command_lower):
                return IntentAction(
                    action=proposed_command,
                    target="system",
                    tier=RiskTier.TIER_3,
                    reasoning=f"{prefix}Contains potentially destructive keyword: '{keyword}'",
                )

        egress_guard = KestrelEgressService()
        for url in cls.URL_PATTERN.findall(proposed_command):
            verdict = egress_guard.evaluate_target(url)
            if not verdict.allowed:
                return IntentAction(
                    action=proposed_command,
                    target=url,
                    tier=RiskTier.TIER_3,
                    reasoning=f"{prefix}Blocked outbound target by Kestrel Egress: {verdict.risk_reason}",
                )

        talon = TalonGuardService()
        for tool, args_str in cls.PKG_INSTALL_PATTERN.findall(proposed_command):
            ecosystem = "npm" if tool.lower() == "npm" else "pypi"
            for token in args_str.split():
                if token.startswith("-"):
                    continue
                report = talon.inspect_package(token, ecosystem=ecosystem)
                if not report.approved:
                    reason = "; ".join(report.warnings) or f"Risk level {report.risk_level}"
                    return IntentAction(
                        action=proposed_command,
                        target=report.package_name or token,
                        tier=RiskTier.TIER_3,
                        reasoning=f"{prefix}Supply-chain risk detected by Talon Guard: {reason}",
                    )

        for keyword in cls.WRITE_KEYWORDS:
            if re.search(rf"\b{keyword}\b", command_lower):
                return IntentAction(
                    action=proposed_command,
                    target="system",
                    tier=RiskTier.TIER_2,
                    reasoning=f"{prefix}Contains state-modifying keyword: '{keyword}'",
                )

        return IntentAction(
            action=proposed_command,
            target="system",
            tier=RiskTier.TIER_1,
            reasoning=f"{prefix}Action appears to be safe and read-only.",
        )
