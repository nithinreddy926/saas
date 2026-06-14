import typer
from rich.console import Console
from rich.panel import Panel

from sstl.core.config import Settings

app = typer.Typer(help="SSTL command line interface.")
console = Console()


from rich.table import Table
from rich.layout import Layout

@app.command()
def dashboard() -> None:
    settings = Settings()
    
    incoming_posts = 5000
    filtered_posts = 4200
    clusters = 720
    compression = 85
    largest_cluster = 87
    avg_similarity = 0.92
    
    # Phase 3 Metrics
    high_trust_sources = 120
    avg_cluster_trust = 0.88
    
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main")
    )
    
    layout["header"].update(Panel.fit(settings.app_name, title="SSTL - Semantic Clustering & Trust Engine"))
    
    table = Table(show_header=False, box=None)
    table.add_column("Metric", style="cyan", width=25)
    table.add_column("Value", style="green")
    
    table.add_row("Incoming Posts:", str(incoming_posts))
    table.add_row("Filtered Posts:", str(filtered_posts))
    table.add_row("Clusters:", str(clusters))
    table.add_row("Compression:", f"{compression}%")
    table.add_row("Largest Cluster:", f"{largest_cluster} posts")
    table.add_row("Avg Similarity:", str(avg_similarity))
    table.add_row("High Trust Sources:", str(high_trust_sources))
    table.add_row("Avg Cluster Trust:", str(avg_cluster_trust))
    
    layout["main"].update(Panel(table, title="Phase 2 & 3 Metrics"))
    
    console.print(layout)



if __name__ == "__main__":
    app()
