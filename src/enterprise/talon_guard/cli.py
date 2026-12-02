import typer
from .service import TalonGuardService

app = typer.Typer(help="Talon Guard supply-chain dependency audit commands.")


@app.command()
def verify(package_spec: str, ecosystem: str = "pypi") -> None:
    """Verify a dependency specification against supply-chain and typosquatting checks."""
    report = TalonGuardService().inspect_package(package_spec, ecosystem=ecosystem)
    verdict = "APPROVED" if report.approved else "BLOCKED"
    typer.echo(f"[{verdict}] {report.ecosystem}:{report.package_name} (Risk: {report.risk_level})")
