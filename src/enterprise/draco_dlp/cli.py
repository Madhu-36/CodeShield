import typer
from .service import DracoDLPService

app = typer.Typer(help="Draco DLP secret and credential redaction commands.")


@app.command()
def redact(payload: str) -> None:
    """Scan payload text and print redacted safe output."""
    result = DracoDLPService().scan_and_redact(payload)
    typer.echo(f"[leaks={result.secrets_found}] {result.redacted_text}")
