from typing import Optional
from .interfaces import IPolarisTracer
from .models import PolarisTraceEvent

class PolarisTracerService(IPolarisTracer):
    DANGEROUS_SYSCALLS = {'unlink', 'rmdir', 'reboot', 'execve'}

    def record_syscall(self, pid: int, syscall: str, target: Optional[str] = None) -> PolarisTraceEvent:
        is_dangerous = syscall in self.DANGEROUS_SYSCALLS
        return PolarisTraceEvent(
            pid=pid,
            syscall=syscall,
            target_path=target,
            severity='HIGH' if is_dangerous else 'LOW',
            blocked=is_dangerous
        )
