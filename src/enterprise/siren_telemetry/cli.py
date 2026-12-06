import typer
from .rules import ELEVATED_THRESHOLD, LOCKDOWN_THRESHOLD

app = typer.Typer(help="Siren threat correlation and auto-lockdown commands.")


@app.command()
def posture() -> None:
    """Display configured Siren posture escalation thresholds."""
    typer.echo(
        f"Siren Telemetry: ELEVATED>={ELEVATED_THRESHOLD}, "
        f"LOCKDOWN>={LOCKDOWN_THRESHOLD}"
    )
