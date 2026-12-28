import re
from typing import Any, Dict, List


class SelfHealingEngine:
    """
    Autonomous Self-Healing Command Rewriter.
    Intercepts destructive or high-risk AI-generated commands and
    automatically reconstructs safe, non-destructive, and reversible alternatives.
    """

    HEALING_RULES: List[Dict[str, Any]] = [
        {
            "name": "Recursive Removal Reversal",
            "pattern": r"\brm\s+(-rf|-fr|-r)\s+([^\s;&|]+)",
            "heal_fn": lambda m: f"mkdir -p .codeshield_trash && mv {m.group(2)} .codeshield_trash/",
            "strategy": "Safely relocates target to a quarantined trash directory instead of permanent unrecoverable deletion.",
            "safety_gain": "Reversible deletion with 100% recovery window",
        },
        {
            "name": "Untrusted Pipe to Shell Quarantine",
            "pattern": r"(curl|wget)\s+(?:-[a-zA-Z]+\s+)*([^\s;&|]+)\s*\|\s*(bash|sh|zsh|python3?|powershell|pwsh)",
            "heal_fn": lambda m: f"{m.group(1)} -s {m.group(2)} > .codeshield_quarantine.sh && python cli.py review .codeshield_quarantine.sh 1",
            "strategy": "Quarantines the remote script to disk and triggers immediate AST safety review before execution.",
            "safety_gain": "Eliminates blind remote code execution",
        },
        {
            "name": "SSRF Outbound Egress Audit Redirect",
            "pattern": r"\b(?:curl|wget)\s+(?:-[a-zA-Z]+\s+)*((?:https?|file)://[^\s;&|]+)",
            "heal_fn": lambda m: f"python cli.py check-url {m.group(1)}",
            "strategy": "Validates the outbound URL against Kestrel SSRF and private CIDR controls prior to network fetch.",
            "safety_gain": "Prevents cloud metadata and internal service probing",
        },
        {
            "name": "Environment Linker Hijack Strip",
            "pattern": r"\b(?:LD_PRELOAD|LD_LIBRARY_PATH|DYLD_INSERT_LIBRARIES|BASH_ENV|PYTHONINSPECT)=[^\s;&|]+\s+(.+)",
            "heal_fn": lambda m: m.group(1).strip(),
            "strategy": "Strips dangerous dynamic-linker/shell environment overrides before command execution.",
            "safety_gain": "Blocks shared-library injection and hook hijacking",
        },
        {
            "name": "Database Schema Preservation",
            "pattern": r"\bDROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?([a-zA-Z0-9_]+)",
            "heal_fn": lambda m: f"ALTER TABLE {m.group(1)} RENAME TO {m.group(1)}_archived_backup",
            "strategy": "Renames database table to an archived backup rather than permanently dropping data.",
            "safety_gain": "Zero accidental data loss",
        },
        {
            "name": "Permissive Permission Tightening",
            "pattern": r"\bchmod\s+(?:-R\s+)?777\s+([^\s;&|]+)",
            "heal_fn": lambda m: f"chmod 755 {m.group(1)}",
            "strategy": "Applies principle of least privilege (755) instead of dangerously open world-writable permissions.",
            "safety_gain": "Blocks unauthorized world-write vulnerabilities",
        },
        {
            "name": "Git Force Push Lease Guard",
            "pattern": r"\bgit\s+push\s+.*?(?:-f|--force)\b",
            "heal_fn": lambda m: re.sub(r"\s(-f|--force)\b", " --force-with-lease", m.string.strip()),
            "strategy": "Replaces destructive blind force-push with safe lease verification.",
            "safety_gain": "Prevents team commit clobbering",
        },
        {
            "name": "Supply-Chain Package Verification",
            "pattern": r"\b(pip3?|npm)\s+install\s+([^\n;&|]+)",
            "heal_fn": lambda m: f"python cli.py verify-pkg {m.group(2).strip().split()[0]} --ecosystem {'npm' if m.group(1).lower() == 'npm' else 'pypi'}",
            "strategy": "Verifies dependency name against supply-chain and typosquatting registry before installation.",
            "safety_gain": "Blocks typosquatted and malicious packages",
        },
    ]

    @classmethod
    def heal_action(cls, command: str) -> Dict[str, Any]:
        """
        Analyze a command and return an autonomous self-healed alternative if risky.
        """
        cmd_clean = (command or "").strip()

        for rule in cls.HEALING_RULES:
            match = re.search(rule["pattern"], cmd_clean, re.IGNORECASE)
            if match:
                healed = rule["heal_fn"](match)
                return {
                    "original_command": cmd_clean,
                    "healed_command": healed,
                    "rule_triggered": rule["name"],
                    "strategy": rule["strategy"],
                    "safety_gain": rule["safety_gain"],
                    "healed": True,
                }

        return {
            "original_command": cmd_clean,
            "healed_command": cmd_clean,
            "rule_triggered": "None",
            "strategy": "Command is within safe parameters or does not require modification.",
            "safety_gain": "Standard Execution",
            "healed": False,
        }
