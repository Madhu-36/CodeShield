from pathlib import Path
from src.enterprise.warden_rbac.cache import rbac_decision_cache
from src.enterprise.warden_rbac.models import RolePolicy
from src.enterprise.warden_rbac.service import WardenRBACService


def test_warden_allows_authorized_role_in_workspace(tmp_path: Path):
    service = WardenRBACService(RolePolicy(workspace_root=str(tmp_path)))
    res = service.authorize("reader", "read", "src/app.py")
    assert res.allowed is True
    assert res.resolved_path is not None


def test_warden_denies_missing_capability_and_unknown_role(tmp_path: Path):
    service = WardenRBACService(RolePolicy(workspace_root=str(tmp_path)))
    write_attempt = service.authorize("reader", "write", "src/app.py")
    unknown_role = service.authorize("guest", "read", "src/app.py")

    assert write_attempt.allowed is False
    assert unknown_role.allowed is False


def test_warden_blocks_path_traversal_and_protected_writes(tmp_path: Path):
    service = WardenRBACService(RolePolicy(workspace_root=str(tmp_path)))
    traversal = service.authorize("maintainer", "write", "../../etc/passwd")
    hook_write = service.authorize("maintainer", "write", ".git/hooks/pre-commit")
    env_write = service.authorize("maintainer", "write", ".env")

    assert traversal.allowed is False
    assert hook_write.allowed is False
    assert env_write.allowed is False


def test_warden_cache_behavior(tmp_path: Path):
    service = WardenRBACService(RolePolicy(workspace_root=str(tmp_path)))

    @rbac_decision_cache(maxsize=16)
    def check(role: str, cap: str, target: str) -> bool:
        return service.authorize(role, cap, target).allowed

    assert check("tester", "execute_test", "tests/test_policy.py") is True
    assert check("tester", "execute_test", "tests/test_policy.py") is True
    assert check.cache_info().hits == 1
