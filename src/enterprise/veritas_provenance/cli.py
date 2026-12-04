import typer
from .service import VeritasProvenanceService

app = typer.Typer(help="Veritas artifact provenance attestation commands.")


@app.command()
def attest(artifact_path: str, session_id: str = "cli-session") -> None:
    """Compute SHA-256 provenance attestation for a workspace artifact string."""
    service = VeritasProvenanceService()
    att = service.create_attestation(artifact_path, artifact_path.encode("utf-8"), session_id)
    typer.echo(f"[ATTESTED] {att.artifact_path} sha256={att.sha256_digest[:12]}... slsa=L{att.slsa_level}")
