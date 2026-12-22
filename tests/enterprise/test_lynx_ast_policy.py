from src.enterprise.lynx_ast_policy.cache import ast_digest_cache
from src.enterprise.lynx_ast_policy.service import LynxAstPolicyService


def test_lynx_allows_clean_python_code():
    service = LynxAstPolicyService()
    report = service.inspect_code("import subprocess\nsubprocess.run(['git', 'status'], shell=False)\n")
    assert report.safe is True
    assert report.parse_error is False
    assert report.findings == []


def test_lynx_flags_dangerous_sinks_and_shell_true():
    service = LynxAstPolicyService()
    code = (
        "import os, subprocess, pickle\n"
        "eval('1+1')\n"
        "os.system('id')\n"
        "subprocess.run('whoami', shell=True)\n"
        "pickle.loads(b'data')\n"
    )
    report = service.inspect_code(code)
    sinks = {f.sink for f in report.findings}
    assert report.safe is False
    assert {"eval", "os.system", "subprocess.run(shell=True)", "pickle.loads"} <= sinks


def test_lynx_handles_syntax_errors_safely():
    service = LynxAstPolicyService()
    report = service.inspect_code("def broken(:\n  pass")
    assert report.safe is False
    assert report.parse_error is True


def test_lynx_digest_cache_hits():
    service = LynxAstPolicyService()

    @ast_digest_cache(maxsize=16)
    def cached_scan(src: str) -> bool:
        return service.inspect_code(src).safe

    assert cached_scan("x = 1 + 2") is True
    assert cached_scan("x = 1 + 2") is True
    assert cached_scan.cache_info().hits == 1
