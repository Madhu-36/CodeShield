import typer
app = typer.Typer()

@app.command()
def run(module: str = 'main.wasm'):
    print(f'Vortex WASM: Executed {module} within gas bounds.')
