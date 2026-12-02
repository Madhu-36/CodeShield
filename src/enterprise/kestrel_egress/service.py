import ipaddress
from typing import Optional
from urllib.parse import urlparse
from .interfaces import IKestrelEgress
from .models import EgressPolicyConfig, EgressVerdict


class KestrelEgressService(IKestrelEgress):
    """Evaluates outbound URLs to prevent SSRF, metadata theft, and unauthorized egress."""

    def __init__(self, config: Optional[EgressPolicyConfig] = None) -> None:
        """Initialize the egress firewall with an optional policy configuration."""
        self.config = config or EgressPolicyConfig()

    def evaluate_target(self, target_url: str) -> EgressVerdict:
        """Validate scheme, hostname allow/denylists, and IP ranges for a target URL."""
        cleaned = (target_url or "").strip()
        if not cleaned:
            return EgressVerdict(
                target=cleaned,
                allowed=False,
                risk_reason="Empty target URL is not permitted.",
            )

        parsed = urlparse(cleaned)
        scheme = parsed.scheme.lower()
        if scheme not in self.config.allowed_schemes:
            return EgressVerdict(
                target=cleaned,
                hostname=parsed.hostname,
                allowed=False,
                risk_reason=f"Unsupported or high-risk scheme: '{scheme or 'missing'}'.",
            )

        hostname = (parsed.hostname or "").lower()
        if not hostname:
            return EgressVerdict(
                target=cleaned,
                allowed=False,
                risk_reason="Missing hostname in target URL.",
            )

        if self._is_blocked_ip(hostname):
            return EgressVerdict(
                target=cleaned,
                hostname=hostname,
                allowed=False,
                risk_reason=f"Blocked private, loopback, or link-local IP target: {hostname}.",
            )

        if any(hostname == d.lower() or hostname.endswith(f".{d.lower()}") for d in self.config.blocked_domains):
            return EgressVerdict(
                target=cleaned,
                hostname=hostname,
                allowed=False,
                risk_reason=f"Hostname '{hostname}' matches egress denylist.",
            )

        if self.config.allowed_domains is not None:
            permitted = any(
                hostname == d.lower() or hostname.endswith(f".{d.lower()}")
                for d in self.config.allowed_domains
            )
            if not permitted:
                return EgressVerdict(
                    target=cleaned,
                    hostname=hostname,
                    allowed=False,
                    risk_reason=f"Hostname '{hostname}' is not in the configured allowlist.",
                )

        return EgressVerdict(
            target=cleaned,
            hostname=hostname,
            allowed=True,
            risk_reason="Outbound target satisfies egress policy.",
        )

    def _is_blocked_ip(self, hostname: str) -> bool:
        """Return True if hostname parses as a non-public IP when private blocking is enabled."""
        if not self.config.block_private_ips:
            return False
        try:
            addr = ipaddress.ip_address(hostname)
        except ValueError:
            return False
        return (
            addr.is_private
            or addr.is_loopback
            or addr.is_link_local
            or addr.is_multicast
            or addr.is_reserved
            or addr.is_unspecified
        )
