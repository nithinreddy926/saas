import typer
from rich.console import Console
from rich.panel import Panel

from sstl.core.config import Settings

app = typer.Typer(help="SSTL command line interface.")
console = Console()


@app.command()
def dashboard() -> None:
    settings = Settings()
    console.print(Panel.fit(settings.app_name, title="SSTL"))


if __name__ == "__main__":
    app()
