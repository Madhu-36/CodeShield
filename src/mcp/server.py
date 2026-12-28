import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.audit.merkle_ledger import MerkleAuditLedger
from src.bridge.phone_bridge import IQOOPhoneBridge
from src.engine.healer import SelfHealingEngine
from src.engine.pipeline import SecurityPipeline
from src.enterprise.draco_dlp.service import DracoDLPService
from src.enterprise.mirage_sandbox.models import WriteOperation
from src.enterprise.mirage_sandbox.service import MirageSandboxService
from src.enterprise.warden_rbac.models import RolePolicy
from src.enterprise.warden_rbac.service import WardenRBACService
from src.slicer.ast_parser import CodeSlicer


class CodeShieldMCPServer:
    """
    Model Context Protocol (MCP) Server v2.5 for CodeShield.
    Exposes zero-trust verification, path-confined AST slicing, autonomous self-healing,
    DLP output redaction, virtual write-staging previews, and Siren posture telemetry.
    """

    TOOLS = [
        {
            "name": "codeshield_verify_action",
            "description": "Evaluates proposed terminal commands using Canary traps, Unicode sanitization, Policy Gate, SSRF, supply-chain checks, and NPU validation.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The exact shell command or script proposed for execution.",
                    }
                },
                "required": ["command"],
            },
        },
        {
            "name": "codeshield_slice_context",
            "description": "Performs Warden-confined Tree-Sitter AST context slicing to extract only the target function or method inside the workspace.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Workspace-relative path to the source file to slice.",
                    },
                    "line_number": {
                        "type": "integer",
                        "description": "Line number within the method to extract.",
                    },
                },
                "required": ["file_path", "line_number"],
            },
        },
        {
            "name": "codeshield_npu_status",
            "description": "Returns the live hardware telemetry of the paired iQOO smartphone and Snapdragon NPU via Office Kit.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "codeshield_execute_sandboxed",
            "description": "Evaluates and executes verified Tier 1/2 actions inside CodeShield's sandbox with DLP output redaction and Merkle audit logging.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Command to execute in sandbox.",
                    }
                },
                "required": ["command"],
            },
        },
        {
            "name": "codeshield_heal_action",
            "description": "Rewrites destructive or risky agent commands into safe, non-destructive equivalents.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Risky shell or SQL command to rewrite safely.",
                    }
                },
                "required": ["command"],
            },
        },
        {
            "name": "codeshield_redact_output",
            "description": "Scans text or command logs with Draco DLP to mask secrets, tokens, and PEM keys.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text payload to inspect and redact.",
                    }
                },
                "required": ["text"],
            },
        },
        {
            "name": "codeshield_posture_status",
            "description": "Returns current Siren threat posture (NOMINAL/ELEVATED/LOCKDOWN) and Merkle audit ledger integrity summary.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "codeshield_preview_writes",
            "description": "Stages proposed file mutations in Mirage Sandbox to check protected globs and write blast radius before modifying disk.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "operations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "path": {"type": "string"},
                                "content": {"type": "string"},
                                "previous_sha256": {"type": "string"},
                            },
                            "required": ["path", "content"],
                        },
                        "description": "Batch of proposed file writes to preview virtually.",
                    }
                },
                "required": ["operations"],
            },
        },
    ]

    def __init__(
        self,
        workspace_root: str = ".",
        pipeline: Optional[SecurityPipeline] = None,
    ) -> None:
        self.workspace_root = str(Path(workspace_root).resolve())
        self.pipeline = pipeline or SecurityPipeline()
        self.rbac = WardenRBACService(RolePolicy(workspace_root=self.workspace_root))
        self.dlp = DracoDLPService()
        self.mirage = MirageSandboxService()
        self.slicer = CodeSlicer()

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "codeshield-mcp", "version": "2.5.0"},
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self.TOOLS}}

        if method == "tools/call":
            tool_name = params.get("name", "")
            arguments = params.get("arguments", {})
            return self._call_tool(req_id, tool_name, arguments)

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method '{method}' not found"},
        }

    @staticmethod
    def _text_result(req_id: Any, text: str, is_error: bool = False) -> Dict[str, Any]:
        resp: Dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": text}]},
        }
        if is_error:
            resp["isError"] = True
        return resp

    def _call_tool(self, req_id: Any, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name == "codeshield_verify_action":
            command = args.get("command", "")
            report = self.pipeline.process(command, execute_command=False, record_audit=False)
            return self._text_result(
                req_id,
                json.dumps(
                    {
                        "command": report.action,
                        "risk_tier": report.tier,
                        "reasoning": report.reasoning,
                        "npu_approved": report.npu_approved,
                        "freshness_verified": report.freshness_verified,
                        "npu_latency_ms": report.npu_latency_ms,
                        "hardware_token": report.hardware_token,
                        "healed_command": report.healed_command,
                        "posture": report.posture.posture,
                    },
                    indent=2,
                ),
            )

        if name == "codeshield_slice_context":
            file_path = args.get("file_path", "")
            line_no = args.get("line_number", 1)
            decision = self.rbac.authorize("reader", "read", file_path)
            if not decision.allowed or not decision.resolved_path:
                return self._text_result(req_id, f"ACCESS DENIED by Warden RBAC: {decision.reason}", is_error=True)

            resolved = decision.resolved_path
            if any(marker in resolved.lower().replace("\\", "/") for marker in ["/.env", "/id_rsa"]):
                return self._text_result(req_id, "ACCESS DENIED: Reading protected secret files is blocked.", is_error=True)

            try:
                with open(resolved, "r", encoding="utf-8") as f:
                    src = f.read()
                slice_code = self.slicer.get_slice_for_line(src, line_no) or "Could not extract slice"
                redacted = self.dlp.scan_and_redact(slice_code).redacted_text
                return self._text_result(req_id, redacted)
            except Exception as e:
                return self._text_result(req_id, f"Error slicing file: {str(e)}", is_error=True)

        if name == "codeshield_npu_status":
            dev = IQOOPhoneBridge().detect_device()
            return self._text_result(
                req_id,
                json.dumps(
                    {
                        "device_model": dev.device_model,
                        "npu_chipset": dev.npu_chipset,
                        "npu_status": dev.npu_status,
                        "relay_mode": dev.connection_mode,
                        "latency_ms": dev.inference_latency_ms,
                        "hardware_key": dev.biometric_hardware_key,
                    },
                    indent=2,
                ),
            )

        if name == "codeshield_execute_sandboxed":
            command = args.get("command", "")
            report = self.pipeline.process(command, execute_command=True, record_audit=True)
            return self._text_result(
                req_id,
                json.dumps(
                    {
                        "success": report.execution_success,
                        "tier": report.tier,
                        "output": report.output,
                        "healed_command": report.healed_command,
                        "redacted_secrets_count": report.redacted_secrets_count,
                        "posture": report.posture.posture,
                    },
                    indent=2,
                ),
            )

        if name == "codeshield_heal_action":
            command = args.get("command", "")
            return self._text_result(req_id, json.dumps(SelfHealingEngine.heal_action(command), indent=2))

        if name == "codeshield_redact_output":
            text = args.get("text", "")
            return self._text_result(req_id, self.dlp.scan_and_redact(text).model_dump_json(indent=2))

        if name == "codeshield_posture_status":
            posture = self.pipeline.telemetry.evaluate_posture()
            valid, count, msg = MerkleAuditLedger.verify_ledger()
            return self._text_result(
                req_id,
                json.dumps(
                    {
                        "posture": posture.model_dump(),
                        "audit_ledger_valid": valid,
                        "audit_blocks": count,
                        "audit_summary": msg,
                    },
                    indent=2,
                ),
            )

        if name == "codeshield_preview_writes":
            raw_ops: List[dict] = args.get("operations", [])
            try:
                ops = [WriteOperation(**op) for op in raw_ops]
                preview = self.mirage.preview_batch(ops)
                return self._text_result(req_id, preview.model_dump_json(indent=2))
            except Exception as exc:
                return self._text_result(req_id, f"Invalid write preview payload: {exc}", is_error=True)

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32602, "message": f"Unknown tool name: {name}"},
        }

    def run_stdio(self) -> None:
        """Standard stdio loop for MCP clients."""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                resp = self.handle_request(req)
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
            except Exception as e:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {str(e)}"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()
