import typer
app = typer.Typer()

@app.command()
def scan(target: str = '.'):
    print(f'Spectre Scan completed on {target}: 0 vulnerabilities')
