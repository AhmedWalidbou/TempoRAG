import sys
sys.path.insert(0, ".")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
from src.graph.event_graph import EventGraph
import os


OUTPUT_FILE = "data/event_graph.png"

ENTITY_COLORS = {
    "Apple": "#FF6B6B",
    "Google": "#4ECDC4",
    "Microsoft": "#45B7D1",
    "Amazon": "#96CEB4",
    "Samsung": "#FFEAA7",
    "Meta": "#DDA0DD",
    "Airbus": "#98D8C8",
    "general": "#D3D3D3"
}

RELATION_COLORS = {
    "EVOLUE_VERS": "#2ECC71",
    "PRECEDE": "#3498DB",
    "CONTREDIT": "#E74C3C",
    "CONFIRME": "#F39C12"
}


def visualize_graph(graph: EventGraph) -> None:
    """
    Generate and save a visualization of the event graph.
    """
    G = graph.graph

    if len(G.nodes) == 0:
        print("Graph is empty — nothing to visualize")
        return

    print(f"Visualizing graph: {len(G.nodes)} nodes, {len(G.edges)} edges")

    plt.figure(figsize=(20, 14))
    plt.title(
        "TempoRAG — Event Evolution Graph\n"
        f"{len(G.nodes)} events | {len(G.edges)} relations | {len(graph.entity_index)} entities",
        fontsize=16,
        fontweight="bold",
        pad=20
    )

    pos = nx.spring_layout(G, k=2, seed=42)

    node_colors = []
    for node_id in G.nodes:
        entity = G.nodes[node_id].get("entity", "general")
        color = ENTITY_COLORS.get(entity, "#D3D3D3")
        node_colors.append(color)

    edge_colors = []
    for u, v, data in G.edges(data=True):
        relation = data.get("relation", "PRECEDE")
        color = RELATION_COLORS.get(relation, "#95A5A6")
        edge_colors.append(color)

    nx.draw_networkx_nodes(
        G, pos,
        node_color=node_colors,
        node_size=300,
        alpha=0.9
    )

    nx.draw_networkx_edges(
        G, pos,
        edge_color=edge_colors,
        arrows=True,
        arrowsize=15,
        width=1.5,
        alpha=0.7,
        connectionstyle="arc3,rad=0.1"
    )

    entity_patches = [
        mpatches.Patch(color=color, label=entity)
        for entity, color in ENTITY_COLORS.items()
        if entity in graph.entity_index
    ]

    relation_patches = [
        mpatches.Patch(color=color, label=relation)
        for relation, color in RELATION_COLORS.items()
    ]

    legend1 = plt.legend(
        handles=entity_patches,
        title="Entities",
        loc="upper left",
        fontsize=9
    )
    plt.gca().add_artist(legend1)
    plt.legend(
        handles=relation_patches,
        title="Relations",
        loc="upper right",
        fontsize=9
    )

    plt.axis("off")
    plt.tight_layout()

    os.makedirs("data", exist_ok=True)
    plt.savefig(OUTPUT_FILE, dpi=150, bbox_inches="tight")
    print(f"Graph saved: {OUTPUT_FILE}")
    plt.close()


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    visualize_graph(graph)

    print("Module 2 — graph_visualizer.py DONE")
    print(f"Open: data/event_graph.png")