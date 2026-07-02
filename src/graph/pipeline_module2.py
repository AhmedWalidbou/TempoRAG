import sys
sys.path.insert(0, ".")
from src.ingestion.rss_collector import collect_articles
from src.ingestion.temporal_parser import parse_articles
from src.ingestion.chunker import chunk_all
from src.graph.event_graph import EventGraph
from src.graph.graph_query import GraphQuery
from src.graph.graph_visualizer import visualize_graph


def run_module2_pipeline() -> dict:
    """
    Full Module 2 pipeline.
    Ingestion → Chunking → Event Graph → Query → Visualization
    """
    print("=" * 60)
    print("TempoRAG — Module 2 : Event Evolution Graph")
    print("=" * 60)

    print("\n[1/5] Collecting articles from RSS feeds...")
    df = collect_articles()
    print(f"  Collected: {len(df)} articles")

    print("\n[2/5] Parsing temporal metadata...")
    chunks = parse_articles(df)
    print(f"  Parsed: {len(chunks)} temporal chunks")

    print("\n[3/5] Chunking and deduplication...")
    chunks = chunk_all(chunks)
    print(f"  Final chunks: {len(chunks)}")

    print("\n[4/5] Building event evolution graph...")
    graph = EventGraph()
    graph.build_from_chunks(chunks)
    graph.save()

    stats = graph.get_stats()
    print(f"  Nodes    : {stats['total_nodes']}")
    print(f"  Edges    : {stats['total_edges']}")
    print(f"  Entities : {stats['entities']}")

    print("\n[5/5] Running graph queries...")
    query = GraphQuery(graph)

    summary = query.get_graph_summary()

    print("\n  Entity breakdown:")
    for entity, info in summary["entities"].items():
        if entity != "general":
            print(f"    {entity}: {info['total_events']} events | types: {info['fact_types']}")

    print("\n[6/6] Generating visualization...")
    visualize_graph(graph)
    print("  Graph saved: data/event_graph.png")

    print("\n" + "=" * 60)
    print("Module 2 COMPLETE")
    print("=" * 60)
    print(f"  Total nodes    : {stats['total_nodes']}")
    print(f"  Total edges    : {stats['total_edges']}")
    print(f"  Total entities : {stats['entities']}")
    print(f"  Graph PNG      : data/event_graph.png")
    print(f"  Graph JSON     : data/event_graph.json")
    print("=" * 60)

    return {
        "nodes": stats["total_nodes"],
        "edges": stats["total_edges"],
        "entities": stats["entities"],
        "graph_file": "data/event_graph.png"
    }


if __name__ == "__main__":
    results = run_module2_pipeline()