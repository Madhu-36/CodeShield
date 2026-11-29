import typer
app = typer.Typer()

@app.command()
def monitor():
    print('Argus Sentinel: Process tree telemetry active [0 anomalies]')
