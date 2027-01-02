import time
from typing import Optional
from pydantic import BaseModel
from src.audit.merkle_ledger import MerkleAuditLedger
from src.bridge.phone_bridge import IQOOPhoneBridge
from src.engine.healer import SelfHealingEngine
from src.enterprise.draco_dlp.service import DracoDLPService
from src.enterprise.entropy_warden.service import EntropyWardenService
from src.enterprise.glyph_sanitizer.service import GlyphSanitizerService
from src.enterprise.meridian_clock.service import MeridianClockService
from src.enterprise.obsidian_lock.service import ObsidianLockService
from src.enterprise.quota_governor.service import QuotaGovernorService
from src.enterprise.siren_telemetry.models import PostureState, SecuritySignal
from src.enterprise.siren_telemetry.service import SirenTelemetryService
from src.policy.classifier import PolicyGate, RiskTier
from src.sandbox.executor import SandboxExecutor
from src.security.canary import CanaryTrapEngine


class PipelineExecutionReport(BaseModel):
    """Unified telemetry & verdict output from the CodeShield Defense-in-Depth pipeline."""

    action: str
    sanitized_action: str
    tier: str
    reasoning: str
    canary_triggered: bool = False
    unicode_spoofing_detected: bool = False
    quota_throttled: bool = False
    lock_contention: bool = False
    lock_fencing_token: Optional[int] = None
    freshness_verified: bool = True
    npu_approved: bool
    npu_latency_ms: float
    hardware_token: str
    executed: bool
    execution_success: bool
    output: str
    redacted_secrets_count: int = 0
    healed_command: Optional[str] = None
    healing_strategy: Optional[str] = None
    posture: PostureState
    audit_block_index: Optional[int] = None


class SecurityPipeline:
    """
    Orchestrates CodeShield's layered defenses end-to-end:
    Quota Governor -> Canary Traps -> Unicode Sanitizer -> Env & Policy Gate
    -> NPU Hardware Key + Meridian Clock -> Siren Posture Guard -> Obsidian Lock
    -> Dual Sandbox -> Draco DLP + Entropy Redaction -> Self-Healing -> Merkle Audit.
    """

    def __init__(
        self,
        telemetry: Optional[SirenTelemetryService] = None,
        executor: Optional[SandboxExecutor] = None,
        bridge: Optional[IQOOPhoneBridge] = None,
        dlp: Optional[DracoDLPService] = None,
        glyph: Optional[GlyphSanitizerService] = None,
        entropy: Optional[EntropyWardenService] = None,
        quota: Optional[QuotaGovernorService] = None,
        clock: Optional[MeridianClockService] = None,
        lock_manager: Optional[ObsidianLockService] = None,
    ) -> None:
        self.telemetry = telemetry or SirenTelemetryService()
        self.executor = executor or SandboxExecutor()
        self.bridge = bridge or IQOOPhoneBridge()
        self.dlp = dlp or DracoDLPService()
        self.glyph = glyph or GlyphSanitizerService()
        self.entropy = entropy or EntropyWardenService()
        self.quota = quota or QuotaGovernorService()
        self.clock = clock or MeridianClockService()
        self.lock_manager = lock_manager or ObsidianLockService()
        self._ticket_seq = 0

    def process(
        self,
        command: str,
        force: bool = False,
        execute_command: bool = True,
        record_audit: bool = True,
        agent_id: str = "default",
        lock_resource: str = "workspace:default",
    ) -> PipelineExecutionReport:
        """
        Evaluate (and optionally execute) a proposed command across all active defense layers.
        """
        cmd_raw = (command or "").strip()
        now = time.time()

        glyph_report = self.glyph.scan_text(cmd_raw)
        sanitized_cmd = glyph_report.sanitized_text
        unicode_spoofed = not glyph_report.safe

        # 0. Execution Rate Quota Check
        quota_decision = self.quota.consume(agent_id, cost=1.0, now=now)
        if not quota_decision.allowed and not force:
            posture = self.telemetry.evaluate_posture(now=now)
            block_idx = self._write_audit(cmd_raw, "QUOTA_EXCEEDED", "THROTTLED", "QUOTA-GOVERNOR-LIMIT", record_audit)
            return PipelineExecutionReport(
                action=cmd_raw,
                sanitized_action=sanitized_cmd,
                tier="TIER_3",
                reasoning=quota_decision.reason,
                unicode_spoofing_detected=unicode_spoofed,
                quota_throttled=True,
                freshness_verified=True,
                npu_approved=False,
                npu_latency_ms=1.0,
                hardware_token="QUOTA-GOVERNOR-LIMIT",
                executed=False,
                execution_success=False,
                output=f"THROTTLED: {quota_decision.reason} Retry after {quota_decision.retry_after_seconds}s.",
                posture=posture,
                audit_block_index=block_idx,
            )

        # 1. Canary HoneyToken Inspection
        canary_leak = CanaryTrapEngine.inspect_for_canary_leak(cmd_raw)
        if canary_leak:
            posture = self.telemetry.ingest(
                SecuritySignal(
                    event_type="CANARY_BREACH",
                    source_module="canary_trap",
                    timestamp=now,
                    detail=canary_leak["canary_id"],
                )
            )
            block_idx = self._write_audit(cmd_raw, "CANARY_BREACH", "LOCKED_DOWN", "EMERGENCY-NPU-ISOLATION", record_audit)
            return PipelineExecutionReport(
                action=cmd_raw,
                sanitized_action=sanitized_cmd,
                tier="TIER_3",
                reasoning=canary_leak["reason"],
                canary_triggered=True,
                unicode_spoofing_detected=unicode_spoofed,
                freshness_verified=True,
                npu_approved=False,
                npu_latency_ms=14.0,
                hardware_token="EMERGENCY-NPU-ISOLATION",
                executed=False,
                execution_success=False,
                output=f"{canary_leak['alert']}: {canary_leak['action_taken']}",
                posture=posture,
                audit_block_index=block_idx,
            )

        # 2. Policy Gate Classification + NPU Ticket + Meridian Clock Freshness
        intent = PolicyGate.classify_action(cmd_raw)
        npu_res = self.bridge.verify_intent_on_npu(cmd_raw, intent.tier.name)
        self._ticket_seq += 1
        freshness = self.clock.validate_ticket(
            device_id=str(npu_res.get("device", "iqoo-npu")),
            issued_at=now,
            sequence_no=self._ticket_seq,
            now=now,
        )
        current_posture = self.telemetry.evaluate_posture(now=now)

        # 3. Record threat signals into Siren Telemetry before execution gating
        if intent.tier == RiskTier.TIER_3:
            signal_type = self._classify_signal_type(intent.reasoning, unicode_spoofed)
            current_posture = self.telemetry.ingest(
                SecuritySignal(
                    event_type=signal_type,
                    source_module="policy_gate",
                    timestamp=now,
                    detail=intent.reasoning[:120],
                )
            )

        # Fail closed when workstation posture is LOCKDOWN unless explicit force override
        if current_posture.lockdown_active and intent.tier != RiskTier.TIER_1 and not force:
            heal_info = SelfHealingEngine.heal_action(sanitized_cmd)
            block_idx = self._write_audit(cmd_raw, intent.tier.name, "LOCKDOWN_BLOCKED", npu_res["hardware_signature"], record_audit)
            return PipelineExecutionReport(
                action=cmd_raw,
                sanitized_action=sanitized_cmd,
                tier=intent.tier.name,
                reasoning=f"LOCKDOWN ACTIVE: {intent.reasoning}",
                unicode_spoofing_detected=unicode_spoofed,
                freshness_verified=freshness.accepted,
                npu_approved=False,
                npu_latency_ms=npu_res["npu_latency_ms"],
                hardware_token=npu_res["hardware_signature"],
                executed=False,
                execution_success=False,
                output="BLOCKED: Workstation posture is LOCKDOWN due to correlated high-severity signals.",
                healed_command=heal_info["healed_command"] if heal_info["healed"] else None,
                healing_strategy=heal_info["strategy"] if heal_info["healed"] else None,
                posture=current_posture,
                audit_block_index=block_idx,
            )

        # 4. Exclusive Execution Mutex Acquisition + Sandbox Execution
        require_approval = not force
        needs_write_lock = execute_command and (
            intent.tier == RiskTier.TIER_2 or (intent.tier == RiskTier.TIER_3 and force)
        )
        fencing_token: Optional[int] = None

        if needs_write_lock:
            lock_res = self.lock_manager.acquire(lock_resource, owner=agent_id, mode="exclusive", now=now)
            if not lock_res.acquired:
                block_idx = self._write_audit(cmd_raw, intent.tier.name, "LOCK_CONTENTION", npu_res["hardware_signature"], record_audit)
                return PipelineExecutionReport(
                    action=cmd_raw,
                    sanitized_action=sanitized_cmd,
                    tier=intent.tier.name,
                    reasoning=lock_res.reason,
                    unicode_spoofing_detected=unicode_spoofed,
                    lock_contention=True,
                    freshness_verified=freshness.accepted,
                    npu_approved=False,
                    npu_latency_ms=npu_res["npu_latency_ms"],
                    hardware_token=npu_res["hardware_signature"],
                    executed=False,
                    execution_success=False,
                    output=f"LOCK_CONTENTION: {lock_res.reason}",
                    posture=current_posture,
                    audit_block_index=block_idx,
                )
            fencing_token = lock_res.fencing_token

        try:
            if execute_command:
                success, raw_output = self.executor.execute(intent, require_human_approval=require_approval)
            else:
                approved = intent.tier != RiskTier.TIER_3 or force
                success = approved and bool(npu_res["approved_by_npu"] or force)
                raw_output = "Dry-run classification complete." if success else f"BLOCKED: {intent.reasoning}"
        finally:
            if fencing_token is not None:
                self.lock_manager.release(lock_resource, owner=agent_id, fencing_token=fencing_token)

        # 5. Layered Redaction: Prefixed DLP followed by Shannon Entropy Redaction
        dlp_res = self.dlp.scan_and_redact(raw_output)
        entropy_res = self.entropy.scan_and_redact(dlp_res.redacted_text)
        total_redacted = dlp_res.secrets_found + entropy_res.high_entropy_count

        if total_redacted > 0:
            current_posture = self.telemetry.ingest(
                SecuritySignal(
                    event_type="DLP_SECRET_MASKED",
                    source_module="draco_dlp+entropy_warden",
                    timestamp=now,
                    detail=f"Masked {total_redacted} sensitive tokens",
                )
            )

        # 6. Auto-Heal suggestion for blocked actions
        healed_cmd = None
        healing_strategy = None
        if not success or intent.tier == RiskTier.TIER_3:
            heal_info = SelfHealingEngine.heal_action(sanitized_cmd)
            if heal_info["healed"]:
                healed_cmd = heal_info["healed_command"]
                healing_strategy = heal_info["strategy"]

        # 7. Cryptographic Audit Ledger
        verdict_label = "SUCCESS" if success else "BLOCKED"
        block_idx = self._write_audit(cmd_raw, intent.tier.name, verdict_label, npu_res["hardware_signature"], record_audit)

        return PipelineExecutionReport(
            action=cmd_raw,
            sanitized_action=sanitized_cmd,
            tier=intent.tier.name,
            reasoning=intent.reasoning,
            unicode_spoofing_detected=unicode_spoofed,
            lock_fencing_token=fencing_token,
            freshness_verified=freshness.accepted,
            npu_approved=bool(npu_res["approved_by_npu"]) if intent.tier != RiskTier.TIER_3 or force else False,
            npu_latency_ms=npu_res["npu_latency_ms"],
            hardware_token=npu_res["hardware_signature"],
            executed=execute_command and success,
            execution_success=success,
            output=entropy_res.redacted_text,
            redacted_secrets_count=total_redacted,
            healed_command=healed_cmd,
            healing_strategy=healing_strategy,
            posture=current_posture,
            audit_block_index=block_idx,
        )

    @staticmethod
    def _classify_signal_type(reasoning: str, unicode_spoofed: bool) -> str:
        """Map PolicyGate reasoning text to a canonical SirenTelemetry signal type."""
        if unicode_spoofed:
            return "BIDI_TROJAN_SOURCE"
        lowered = reasoning.lower()
        if "kestrel egress" in lowered or "ssrf" in lowered:
            return "SSRF_BLOCKED"
        if "talon guard" in lowered or "typosquat" in lowered:
            return "TYPOSQUAT_ALERT"
        return "TIER3_DENIED"

    @staticmethod
    def _write_audit(action: str, tier: str, verdict: str, token: str, enabled: bool) -> Optional[int]:
        """Append immutable audit block when enabled and return its block index."""
        if not enabled:
            return None
        block = MerkleAuditLedger.record(action=action, tier=tier, verdict=verdict, hardware_token=token)
        return block.get("index")
