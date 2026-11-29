from .interfaces import IArgusSentinel
from .models import AnomalyHeuristic

class ArgusSentinelService(IArgusSentinel):
    def inspect_process_tree(self, proc_name: str, forks: int) -> AnomalyHeuristic:
        is_fork_bomb = forks > 50
        score = 95.0 if is_fork_bomb else (forks * 1.5)
        return AnomalyHeuristic(
            process_name=proc_name,
            fork_rate_per_sec=forks,
            suspicion_score=min(score, 100.0),
            quarantined=is_fork_bomb
        )
