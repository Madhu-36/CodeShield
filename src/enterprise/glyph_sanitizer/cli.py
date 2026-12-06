import typer
from .service import GlyphSanitizerService

app = typer.Typer(help="Glyph Unicode spoofing and Trojan Source sanitizer commands.")


@app.command()
def scan(text: str) -> None:
    """Scan a code snippet or command for hidden BiDi controls and homoglyphs."""
    report = GlyphSanitizerService().scan_text(text)
    status = "CLEAN" if report.safe else f"SUSPICIOUS ({len(report.findings)} findings)"
    typer.echo(f"[{status}] {report.sanitized_text}")
