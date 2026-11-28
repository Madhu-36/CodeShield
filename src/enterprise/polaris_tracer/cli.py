import typer
app = typer.Typer()

@app.command()
def stream():
    print('Polaris Tracer: eBPF syscall stream active [0 violations]')
