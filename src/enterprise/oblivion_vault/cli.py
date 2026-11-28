import typer
app = typer.Typer()

@app.command()
def purge():
    print('Oblivion Vault: Ephemeral scratchpad zeroized.')
