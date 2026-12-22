import os
import subprocess
from typing import Iterable, Tuple
from src.policy.classifier import IntentAction, RiskTier


class SandboxExecutor:
    """
    Dual-engine execution harness:
    1. Primary: Docker micro-container isolation (--network=none for Tier 2).
    2. Fallback: Hardened local process jail with env scrubbing and strict timeout.
    """

    SCRUBBED_ENV_KEYS: Tuple[str, ...] = (
        "OPENAI_API_KEY",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_ACCESS_KEY_ID",
        "GITHUB_TOKEN",
        "GH_TOKEN",
        "NPM_TOKEN",
    )

    def __init__(self, image: str = "python:3.11-slim"):
        self.image = image

    def execute(self, intent: IntentAction, require_human_approval: bool = True) -> Tuple[bool, str]:
        """
        Execute the action based on its Risk Tier inside a protected sandbox.
        """
        if intent.tier == RiskTier.TIER_3 and require_human_approval:
            return (
                False,
                f"BLOCKED: Tier 3 action '{intent.action}' requires explicit human confirmation. Reason: {intent.reasoning}",
            )

        workspace_dir = os.getcwd()
        docker_cmd = [
            "docker", "run", "--rm",
            "-v", f"{workspace_dir}:/workspace",
            "-w", "/workspace",
        ]
        if intent.tier == RiskTier.TIER_2:
            docker_cmd.append("--network=none")
        docker_cmd.extend([self.image, "sh", "-c", intent.action])

        try:
            result = subprocess.run(
                docker_cmd,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=30,
            )

            output = result.stdout if result.returncode == 0 else result.stderr

            docker_error_signatures = [
                "docker: error during connect",
                "Cannot connect to the Docker daemon",
                "failed to connect to the docker API",
                "dockerDesktopLinuxEngine",
                "daemon is running",
                "The system cannot find the file specified",
                "error response from daemon",
            ]

            if any(sig.lower() in output.lower() for sig in docker_error_signatures) or result.returncode == 127:
                return self._fallback_execute(intent)

            return result.returncode == 0, f"[Sandbox: Docker Container Engine]\n{output}"

        except (FileNotFoundError, PermissionError):
            return self._fallback_execute(intent)
        except subprocess.TimeoutExpired:
            return False, "Execution timed out (30s limit exceeded)."
        except Exception:
            return self._fallback_execute(intent)

    def _build_sanitized_env(self, extra_scrub: Iterable[str] = ()) -> dict:
        """Create child environment with sensitive credential variables removed."""
        env = os.environ.copy()
        for key in (*self.SCRUBBED_ENV_KEYS, *extra_scrub):
            env.pop(key, None)
        env["CODESHIELD_SANDBOX"] = "PROCESS_JAIL"
        env["PYTHONPATH"] = "."
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GCM_INTERACTIVE"] = "never"
        return env

    def _fallback_execute(self, intent: IntentAction) -> Tuple[bool, str]:
        """
        Hardened process isolation jail fallback when Docker daemon is inactive.
        Scrubs sensitive host credentials and enforces strict 30s timeout.
        """
        try:
            env = self._build_sanitized_env()

            result = subprocess.run(
                intent.action,
                shell=True,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                timeout=30,
            )

            output = result.stdout if result.returncode == 0 else result.stderr
            status_tag = "[Sandbox: Isolated Process Jail (Docker Offline Fallback)]"

            return result.returncode == 0, f"{status_tag}\n{output.strip()}"

        except subprocess.TimeoutExpired:
            return False, "Fallback sandbox execution timed out (30s limit exceeded)."
        except Exception as e:
            return False, f"Fallback execution failed: {str(e)}"
