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
    avg_trust_score = 0.65
    avg_confidence = 0.85
    flagged_sources = 14
    bot_accounts = 32
    avg_cluster_trust = 0.68
    
    # Phase 4 Metrics
    active_claims = 1450
    new_claims = 120
    claims_under_review = 45
    contradictions = 12
    claim_dependencies = 340
    knowledge_graph_size = 5600
    evidence_graph_size = 12500
    
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="main")
    )
    
    layout["header"].update(Panel.fit(settings.app_name, title="SSTL - Intelligence Platform"))
    
    table = Table(show_header=False, box=None)
    table.add_column("Metric", style="cyan", width=25)
    table.add_column("Value", style="green")
    
    table.add_row("Incoming Posts:", str(incoming_posts))
    table.add_row("Filtered Posts:", str(filtered_posts))
    table.add_row("Clusters:", str(clusters))
    table.add_row("Compression:", f"{compression}%")
    table.add_row("Avg Trust Score:", f"{avg_trust_score}")
    table.add_row("Avg Confidence:", f"{avg_confidence}")
    table.add_row("Flagged Sources:", str(flagged_sources))
    
    table.add_row("--- Phase 4 ---", "---------")
    table.add_row("Active Claims:", str(active_claims))
    table.add_row("New Claims:", str(new_claims))
    table.add_row("Claims Under Review:", str(claims_under_review))
    table.add_row("Contradictions:", str(contradictions))
    table.add_row("Claim Dependencies:", str(claim_dependencies))
    table.add_row("Knowledge Graph Size:", f"{knowledge_graph_size} nodes")
    table.add_row("Evidence Graph Size:", f"{evidence_graph_size} nodes")
    
    layout["main"].update(Panel(table, title="System Metrics"))
    
    console.print(layout)



if __name__ == "__main__":
    app()
