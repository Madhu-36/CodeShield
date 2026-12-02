import typer
from .service import KestrelEgressService

app = typer.Typer(help="Kestrel outbound network egress firewall commands.")


@app.command()
def check(url: str) -> None:
    """Evaluate an outbound URL against Kestrel SSRF and egress policy."""
    verdict = KestrelEgressService().evaluate_target(url)
    status = "ALLOWED" if verdict.allowed else "BLOCKED"
    typer.echo(f"[{status}] {verdict.target} -> {verdict.risk_reason}")
