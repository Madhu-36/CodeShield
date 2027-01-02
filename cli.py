import sys
import webbrowser
import typer
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from src.audit.merkle_ledger import MerkleAuditLedger
from src.benchmark.runner import BenchmarkRunner
from src.bridge.phone_bridge import IQOOPhoneBridge
from src.bridge.voice_auth import VoiceBiometricBridge
from src.engine.explainer import EvidenceEngine
from src.engine.healer import SelfHealingEngine
from src.engine.pipeline import SecurityPipeline
from src.enterprise.draco_dlp.service import DracoDLPService
from src.enterprise.halcyon_sbom.service import HalcyonSBOMService
from src.enterprise.kestrel_egress.service import KestrelEgressService
from src.enterprise.lynx_ast_policy.service import LynxAstPolicyService
from src.enterprise.siren_telemetry.rules import ELEVATED_THRESHOLD, LOCKDOWN_THRESHOLD
from src.enterprise.talon_guard.service import TalonGuardService
from src.hooks.manager import HookManager
from src.mcp.server import CodeShieldMCPServer
from src.security.canary import CanaryTrapEngine
from src.slicer.ast_parser import CodeSlicer
from src.slicer.diff_analyzer import GitDiffASTAnalyzer
from src.ui.dashboard import CodeShieldDashboard

# Safe terminal encoding on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

app = typer.Typer(help="CodeShield Dev v2.5: Defense-in-Depth Edge AI Security Layer")
console = Console(safe_box=True)


@app.command()
def execute(command: str, force: bool = typer.Option(False, "--force", "-f", help="Force execution of Tier 3 commands")):
    """
    Evaluate and safely execute a command through Canary, Unicode, PolicyGate, DLP & Merkle Audit layers.
    """
    pipeline = SecurityPipeline()
    report = pipeline.process(command, force=force, execute_command=True, record_audit=True)

    if report.canary_triggered:
        console.print(Panel(f"[bold red][!] EMERGENCY_LOCKDOWN_TRIGGERED[/bold red]\n{report.reasoning}\n{report.output}", style="red"))
        return

    console.print(f"[bold blue]Evaluating intent for action:[/bold blue] {report.action}")
    tier_color = "green" if report.tier == "TIER_1" else "yellow" if report.tier == "TIER_2" else "red"
    console.print(f"Risk Assessment: [bold {tier_color}]{report.tier}[/bold {tier_color}] - {report.reasoning}")

    explanation = EvidenceEngine.generate_explanation(
        action=report.action,
        success=report.execution_success,
        output=report.output,
    )
    console.print(explanation)

    if report.redacted_secrets_count > 0:
        console.print(f"[bold yellow][DLP] Draco masked {report.redacted_secrets_count} sensitive secret pattern(s) from output.[/bold yellow]")

    if report.healed_command:
        console.print(
            Panel(
                f"[bold green]Self-Healing Alternative:[/bold green] {report.healed_command}\n[dim]{report.healing_strategy}[/dim]",
                title="[+] Auto-Heal Recommendation",
                style="green",
            )
        )


@app.command()
def heal(command: str = typer.Argument(..., help="Dangerous command to auto-heal into a safe alternative")):
    """
    Autonomous Self-Healing: Rewrite destructive commands into safe, non-destructive equivalents.
    """
    res = SelfHealingEngine.heal_action(command)

    if res["healed"]:
        console.print(Panel("[bold green][+] COMMAND HEALED AUTOMATICALLY BY CODESHIELD NPU[/bold green]", style="green"))
    else:
        console.print(Panel("[bold cyan][*] COMMAND DOES NOT REQUIRE HEALING[/bold cyan]", style="cyan"))

    table = Table(box=box.SIMPLE)
    table.add_column("Parameter", style="bold white")
    table.add_column("Details", style="cyan")

    table.add_row("Original Proposed", res["original_command"])
    table.add_row("Healed Alternative", f"[bold green]{res['healed_command']}[/bold green]")
    table.add_row("Strategy Applied", res["strategy"])
    table.add_row("Safety Benefit", f"[bold yellow]{res['safety_gain']}[/bold yellow]")
    console.print(table)


@app.command()
def verify_pkg(
    package_spec: str = typer.Argument(..., help="Package specifier to audit (e.g. requests==2.32.3)"),
    ecosystem: str = typer.Option("pypi", "--ecosystem", "-e", help="Registry ecosystem (pypi or npm)"),
):
    """
    Audit a package dependency with Talon Guard for typosquatting and blocklist violations.
    """
    report = TalonGuardService().inspect_package(package_spec, ecosystem=ecosystem)
    style = "green" if report.approved else "red"
    verdict = "APPROVED" if report.approved else "BLOCKED"
    console.print(Panel(f"[bold {style}][{verdict}] {report.ecosystem}:{report.package_name} (Risk: {report.risk_level})[/bold {style}]", style=style))
    if report.warnings:
        for warning in report.warnings:
            console.print(f"[yellow]- {warning}[/yellow]")


@app.command()
def check_url(url: str = typer.Argument(..., help="Outbound URL or host target to evaluate")):
    """
    Inspect an outbound URL with Kestrel Egress for SSRF, private CIDRs, and scheme safety.
    """
    verdict = KestrelEgressService().evaluate_target(url)
    style = "green" if verdict.allowed else "red"
    tag = "ALLOWED" if verdict.allowed else "BLOCKED"
    console.print(f"[bold {style}][{tag}][/bold {style}] {verdict.target} -> {verdict.risk_reason}")


@app.command()
def redact(payload: str = typer.Argument(..., help="Text or log snippet to scrub with Draco DLP")):
    """
    Scan text with Draco DLP and print secret-redacted safe output.
    """
    result = DracoDLPService().scan_and_redact(payload)
    console.print(f"[bold cyan]Secrets Masked:[/bold cyan] {result.secrets_found}")
    console.print(result.redacted_text)


@app.command()
def scan_py(source: str = typer.Argument(..., help="Python code snippet to audit for unsafe AST sinks")):
    """
    Inspect a Python code snippet with Lynx AST Policy without executing it.
    """
    report = LynxAstPolicyService().inspect_code(source)
    style = "green" if report.safe else "red"
    verdict = "SAFE AST" if report.safe else f"UNSAFE ({len(report.findings)} finding(s))"
    console.print(Panel(f"[bold {style}][{verdict}][/bold {style}]", style=style))
    for finding in report.findings:
        console.print(f"[yellow]- L{finding.line} [{finding.severity}] {finding.sink}: {finding.detail}[/yellow]")


@app.command()
def sbom(manifest: str = typer.Option("pyproject.toml", "--manifest", "-m", help="Path to pyproject.toml manifest")):
    """
    Generate a deterministic SBOM and audit SPDX licenses with Halcyon SBOM.
    """
    report = HalcyonSBOMService().audit_pyproject(manifest)
    style = "green" if report.compliant else "red"
    verdict = "COMPLIANT" if report.compliant else "VIOLATIONS DETECTED"
    console.print(Panel(f"[bold {style}][{verdict}] {report.manifest_source} ({report.total_components} packages)[/bold {style}]\nSHA-256: {report.bom_sha256}", style=style))
    table = Table(box=box.SIMPLE)
    table.add_column("Package", style="bold white")
    table.add_column("Version Spec", style="cyan")
    table.add_column("SPDX License", style="green")
    for comp in report.components:
        table.add_row(comp.name, comp.version_spec, comp.spdx_license)
    console.print(table)


@app.command()
def posture():
    """
    Display Siren Telemetry security escalation thresholds and current baseline posture.
    """
    state = SecurityPipeline().telemetry.evaluate_posture()
    console.print(
        Panel(
            f"Posture: [bold green]{state.posture}[/bold green] | "
            f"Window Score: {state.window_score} | "
            f"Thresholds: ELEVATED>={ELEVATED_THRESHOLD}, LOCKDOWN>={LOCKDOWN_THRESHOLD}",
            title="[SIREN] Workstation Threat Posture",
            style="cyan",
        )
    )


@app.command()
def audit(limit: int = typer.Option(5, "--limit", "-l", help="Number of recent ledger blocks to display")):
    """
    Inspect the cryptographic Merkle-Tree audit ledger signed by the iQOO Hardware Key.
    """
    MerkleAuditLedger.render_cli_view(limit)


@app.command()
def audit_verify():
    """
    Mathematically verify the complete cryptographic hash chain of the audit ledger.
    """
    valid, _, msg = MerkleAuditLedger.verify_ledger()
    if valid:
        console.print(f"[bold green][+] Audit Ledger Integrity Verified: {msg}[/bold green]")
    else:
        console.print(f"[bold red][!] Audit Breach Detected: {msg}[/bold red]")


@app.command()
def canary():
    """
    Display active Canary Honeytokens and prompt injection defense status.
    """
    CanaryTrapEngine.render_cli_status()


@app.command()
def voice_auth(
    passphrase: str = typer.Argument(..., help="Voice passphrase spoken into iQOO phone (e.g. 'Authorize Push')"),
    action: str = typer.Option("Tier 3 Privileged Action", "--action", "-a", help="Action being authorized"),
):
    """
    Simulate voice-biometric acoustic verification on the iQOO phone via Snapdragon NPU.
    """
    VoiceBiometricBridge.render_cli_view(passphrase, action)


@app.command()
def review(file_path: str, line_number: int):
    """
    Perform a method-level review of a specific file and line using Tree-Sitter AST slicing.
    """
    console.print(f"[bold blue]Extracting method slice for {file_path}:{line_number}[/bold blue]")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        console.print(f"[bold red]File not found:[/bold red] {file_path}")
        return

    slicer = CodeSlicer()
    slice_content = slicer.get_slice_for_line(source, line_number)

    if slice_content:
        console.print(f"\n[bold green]Extracted AST Context:[/bold green]\n```python\n{slice_content}\n```")
    else:
        console.print("[yellow]Could not determine method slice for given line.[/yellow]")


@app.command()
def diff(base: str = typer.Option("HEAD~1", "--base", "-b", help="Git reference to compare against (e.g. main, HEAD~1)")):
    """
    Perform differential AST risk analysis across modified branch files.
    """
    GitDiffASTAnalyzer.render_cli_report(base)


@app.command()
def dashboard(stream: bool = typer.Option(False, "--stream", "-s", help="Run animated live intercept feed")):
    """
    Display the interactive CodeShield terminal telemetry dashboard and phone status.
    """
    if stream:
        CodeShieldDashboard.run_live_stream()
    else:
        CodeShieldDashboard.render_static_overview()


@app.command()
def benchmark():
    """
    Run empirical performance, token savings, NPU latency, and defense-pipeline benchmarks.
    """
    BenchmarkRunner.run_all()


@app.command()
def bridge():
    """
    Inspect and test connection to the iQOO smartphone via Office Kit / ADB.
    """
    bridge_inst = IQOOPhoneBridge()
    dev = bridge_inst.detect_device()
    console.print(f"[bold green][+] Paired Device:[/bold green] {dev.device_model}")
    console.print(f"[bold cyan]    AI Chipset:[/bold cyan] {dev.npu_chipset}")
    console.print(f"[bold cyan]    NPU Status:[/bold cyan] {dev.npu_status}")
    console.print(f"[bold cyan]    Relay Mode:[/bold cyan] {dev.connection_mode}")
    console.print(f"[bold cyan]    On-Device Latency:[/bold cyan] {dev.inference_latency_ms} ms")
    console.print(f"[bold cyan]    Biometric Key:[/bold cyan] {dev.biometric_hardware_key}")


@app.command()
def mcp():
    """
    Start the native Model Context Protocol (MCP) server v2.5 over stdio.
    """
    server = CodeShieldMCPServer()
    server.run_stdio()


@app.command()
def install_hooks(repo: str = typer.Option(".", "--repo", "-r", help="Path to git repository")):
    """
    Install CodeShield Zero-Trust Pre-Commit Git Hooks.
    """
    ok, msg = HookManager.install_git_hooks(repo)
    if ok:
        console.print(f"[bold green][+] {msg}[/bold green]")
    else:
        console.print(f"[bold red][-] {msg}[/bold red]")


@app.command()
def index(directory: str = "."):
    """
    Index the specified directory into the local RAG database.
    """
    from src.retrieval.rag_index import LocalRepositoryRAG

    console.print(f"[bold blue]Indexing directory:[/bold blue] {directory}")
    rag = LocalRepositoryRAG()
    count = rag.index_directory(directory)
    console.print(f"[bold green]Successfully indexed {count} method/class slices into ChromaDB.[/bold green]")


@app.command()
def console_ui(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = typer.Option(True, "--open/--no-open", help="Open browser automatically")):
    """
    Launch the Cyberpunk Web Security Console in the browser.
    """
    import uvicorn

    url = f"http://{host}:{port}/console"
    console.print(f"[bold cyan][+] Launching CodeShield Web Security Console at:[/bold cyan] {url}")
    if open_browser:
        webbrowser.open(url)
    uvicorn.run("src.server.webhook:app", host=host, port=port, reload=False)


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000):
    """
    Start the CodeShield Gateway Webhook & Web Console Server.
    """
    import uvicorn

    console.print(f"[bold green][+] Starting CodeShield Webhook Server on {host}:{port}...[/bold green]")
    console.print(f"[bold cyan][+] Web Security Console available at: http://{host}:{port}/console[/bold cyan]")
    uvicorn.run("src.server.webhook:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    app()
