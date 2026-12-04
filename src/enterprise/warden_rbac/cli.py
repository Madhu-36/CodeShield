import typer
from .service import WardenRBACService

app = typer.Typer(help="Warden RBAC role capability and path confinement commands.")


@app.command()
def authorize(role: str, capability: str, target_path: str = ".") -> None:
    """Check whether a role is allowed to apply capability to target_path."""
    decision = WardenRBACService().authorize(role, capability, target_path)
    tag = "ALLOWED" if decision.allowed else "DENIED"
    typer.echo(f"[{tag}] role={decision.role} cap={decision.capability} -> {decision.reason}")
