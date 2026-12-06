import typer
from .models import LeasePolicy

app = typer.Typer(help="Vault Lease JIT privilege management commands.")


@app.command()
def status() -> None:
    """Print active JIT privilege lease policy limits."""
    policy = LeasePolicy()
    typer.echo(
        f"Vault Lease: max_ttl={policy.max_ttl_seconds}s, "
        f"max_active={policy.max_active_leases}"
    )
