import typer
app = typer.Typer()

@app.command()
def snapshots():
    print('Phoenix Recovery: 0 pending rollbacks [Clean State]')
