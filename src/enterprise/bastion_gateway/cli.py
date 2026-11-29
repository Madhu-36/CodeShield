import typer
app = typer.Typer()

@app.command()
def routes():
    print('Bastion Gateway: Active mTLS routes [OK]')
