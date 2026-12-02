import typer
from .models import QuorumPolicy

app = typer.Typer(help="Beacon multi-device M-of-N hardware key quorum commands.")


@app.command()
def status() -> None:
    """Display active M-of-N quorum policy thresholds and trusted signers."""
    policy = QuorumPolicy()
    typer.echo(
        f"Beacon Quorum: {policy.required_approvals}-of-{len(policy.trusted_signers)} "
        f"(TTL: {policy.ttl_seconds}s)"
    )
