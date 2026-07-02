import networkx as nx
from datetime import datetime
from typing import List
import json
import os
import sys
sys.path.insert(0, ".")


GRAPH_FILE = "data/event_graph.json"


class EventGraph:
    """
    Temporal event evolution graph.
    Nodes = temporal events (chunks with entity + type + date)
    Edges = relations between events (PRECEDE, EVOLUE_VERS, CONTREDIT, CONFIRME)
    """

    def __init__(self):
        self.graph = nx.DiGraph()
        self.entity_index = {}

    def add_event(self, chunk: dict) -> str:
        """
        Add a temporal event as a node in the graph.
        Returns the node ID.
        """
        node_id = chunk.get("chunk_id", f"chunk_{len(self.graph.nodes)}")

        self.graph.add_node(node_id, **{
            "text": chunk.get("text", "")[:200],
            "entity": chunk.get("entity", "unknown"),
            "fact_type": chunk.get("fact_type", "general"),
            "published": chunk.get("published", datetime.now().isoformat()),
            "valid_until": chunk.get("valid_until", ""),
            "confidence": chunk.get("confidence", 0.5),
            "source": chunk.get("source", ""),
            "url": chunk.get("url", "")
        })

        entity = chunk.get("entity", "unknown")
        if entity not in self.entity_index:
            self.entity_index[entity] = []
        self.entity_index[entity].append(node_id)

        return node_id

    def add_relation(self, node_a: str, node_b: str, relation_type: str, weight: float = 1.0) -> None:
        """
        Add a relation between two events.
        relation_type: PRECEDE, EVOLUE_VERS, CONTREDIT, CONFIRME
        """
        self.graph.add_edge(node_a, node_b, relation=relation_type, weight=weight)

    def build_from_chunks(self, chunks: List[dict]) -> None:
        """
        Build the full graph from a list of temporal chunks.
        1. Add all chunks as nodes
        2. Connect chunks of same entity with temporal relations
        """
        print(f"Building event graph from {len(chunks)} chunks...")

        for chunk in chunks:
            self.add_event(chunk)

        print(f"  Nodes added: {len(self.graph.nodes)}")

        relations_added = 0
        for entity, node_ids in self.entity_index.items():
            if len(node_ids) < 2:
                continue

            sorted_nodes = sorted(
                node_ids,
                key=lambda n: self.graph.nodes[n].get("published", "")
            )

            for i in range(len(sorted_nodes) - 1):
                node_a = sorted_nodes[i]
                node_b = sorted_nodes[i + 1]

                fact_a = self.graph.nodes[node_a].get("fact_type", "")
                fact_b = self.graph.nodes[node_b].get("fact_type", "")

                if fact_a == fact_b:
                    relation = "EVOLUE_VERS"
                else:
                    relation = "PRECEDE"

                self.add_relation(node_a, node_b, relation)
                relations_added += 1

        print(f"  Relations added: {relations_added}")
        print(f"  Entities tracked: {len(self.entity_index)}")

    def get_entity_timeline(self, entity: str) -> List[dict]:
        """
        Get all events for a specific entity sorted by date.
        """
        if entity not in self.entity_index:
            return []

        node_ids = self.entity_index[entity]
        events = []
        for node_id in node_ids:
            node_data = self.graph.nodes[node_id]
            events.append({
                "node_id": node_id,
                **node_data
            })

        events.sort(key=lambda x: x.get("published", ""))
        return events

    def get_stats(self) -> dict:
        """
        Get graph statistics.
        """
        return {
            "total_nodes": len(self.graph.nodes),
            "total_edges": len(self.graph.edges),
            "entities": len(self.entity_index),
            "entity_list": list(self.entity_index.keys())[:10]
        }

    def save(self) -> None:
        """
        Save graph to JSON file.
        """
        os.makedirs("data", exist_ok=True)
        data = nx.node_link_data(self.graph)
        data["entity_index"] = self.entity_index
        with open(GRAPH_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        print(f"Graph saved: {GRAPH_FILE}")

    def load(self) -> bool:
        """
        Load graph from JSON file.
        Returns True if loaded successfully.
        """
        if not os.path.exists(GRAPH_FILE):
            return False
        with open(GRAPH_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.entity_index = data.pop("entity_index", {})
        self.graph = nx.node_link_graph(data)
        print(f"Graph loaded: {len(self.graph.nodes)} nodes, {len(self.graph.edges)} edges")
        return True


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    stats = graph.get_stats()
    print(f"\nGraph stats:")
    print(f"  Nodes    : {stats['total_nodes']}")
    print(f"  Edges    : {stats['total_edges']}")
    print(f"  Entities : {stats['entities']}")
    print(f"  Top entities: {stats['entity_list']}")

    print("\nTimeline for first entity:")
    if stats['entity_list']:
        entity = stats['entity_list'][0]
        timeline = graph.get_entity_timeline(entity)
        print(f"  Entity: {entity} — {len(timeline)} events")
        for event in timeline[:3]:
            print(f"    {event['published']} | {event['fact_type']} | {event['text'][:60]}...")

    graph.save()
    print("\nModule 2 — event_graph.py DONE")