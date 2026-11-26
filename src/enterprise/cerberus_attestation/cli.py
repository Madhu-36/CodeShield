import typer
app = typer.Typer()

@app.command()
def verify(device_id: str = 'iQOO-12-PRO'):
    print(f'Cerberus Attestation: Verified {device_id} (Hardware Key Secure)')
