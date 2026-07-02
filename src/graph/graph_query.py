import sys
sys.path.insert(0, ".")
from src.graph.event_graph import EventGraph
from typing import List


class GraphQuery:
    """
    Query engine for the temporal event graph.
    Answers questions about entity evolution over time.
    """

    def __init__(self, graph: EventGraph):
        self.graph = graph

    def get_entity_evolution(self, entity: str) -> dict:
        """
        Get the complete evolution of an entity over time.
        Returns a sorted list of events with relations.
        """
        timeline = self.graph.get_entity_timeline(entity)

        if not timeline:
            return {
                "entity": entity,
                "found": False,
                "events": [],
                "summary": f"No events found for entity: {entity}"
            }

        events_summary = []
        for event in timeline:
            events_summary.append({
                "date": event.get("published", ""),
                "fact_type": event.get("fact_type", ""),
                "text": event.get("text", "")[:150],
                "confidence": event.get("confidence", 0),
                "valid_until": event.get("valid_until", "")
            })

        return {
            "entity": entity,
            "found": True,
            "total_events": len(timeline),
            "events": events_summary,
            "summary": f"{entity} has {len(timeline)} events tracked from {timeline[0].get('published', '')} to {timeline[-1].get('published', '')}"
        }

    def get_latest_event(self, entity: str) -> dict:
        """
        Get the most recent event for an entity.
        """
        timeline = self.graph.get_entity_timeline(entity)

        if not timeline:
            return {"entity": entity, "found": False}

        latest = timeline[-1]
        return {
            "entity": entity,
            "found": True,
            "date": latest.get("published", ""),
            "fact_type": latest.get("fact_type", ""),
            "text": latest.get("text", "")[:200],
            "confidence": latest.get("confidence", 0),
            "valid_until": latest.get("valid_until", "")
        }

    def get_all_entities(self) -> List[str]:
        """
        Get list of all tracked entities.
        """
        return list(self.graph.entity_index.keys())

    def search_by_fact_type(self, fact_type: str) -> List[dict]:
        """
        Get all events of a specific fact type.
        fact_type: nomination, resultat_financier, strategie, marche, produit, general
        """
        results = []
        for node_id in self.graph.graph.nodes:
            node = self.graph.graph.nodes[node_id]
            if node.get("fact_type", "") == fact_type:
                results.append({
                    "node_id": node_id,
                    "entity": node.get("entity", ""),
                    "date": node.get("published", ""),
                    "text": node.get("text", "")[:150],
                    "confidence": node.get("confidence", 0)
                })

        results.sort(key=lambda x: x.get("date", ""), reverse=True)
        return results

    def get_graph_summary(self) -> dict:
        """
        Get a complete summary of the graph.
        """
        stats = self.graph.get_stats()
        entities_info = {}

        for entity in self.get_all_entities():
            timeline = self.graph.get_entity_timeline(entity)
            entities_info[entity] = {
                "total_events": len(timeline),
                "latest_date": timeline[-1].get("published", "") if timeline else "",
                "fact_types": list(set(e.get("fact_type", "") for e in timeline))
            }

        return {
            "total_nodes": stats["total_nodes"],
            "total_edges": stats["total_edges"],
            "total_entities": stats["entities"],
            "entities": entities_info
        }


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    query = GraphQuery(graph)

    print("=== Graph Summary ===")
    summary = query.get_graph_summary()
    print(f"  Nodes    : {summary['total_nodes']}")
    print(f"  Edges    : {summary['total_edges']}")
    print(f"  Entities : {summary['total_entities']}")

    print("\n=== Entity Evolution : Apple ===")
    evolution = query.get_entity_evolution("Apple")
    print(f"  {evolution['summary']}")
    for event in evolution['events'][:3]:
        print(f"  {event['date']} | {event['fact_type']} | {event['text'][:60]}...")

    print("\n=== Latest Event : Google ===")
    latest = query.get_latest_event("Google")
    if latest["found"]:
        print(f"  {latest['date']} | {latest['fact_type']}")
        print(f"  {latest['text'][:100]}...")

    print("\n=== Events by fact type : strategie ===")
    strategie = query.search_by_fact_type("strategie")
    print(f"  Found: {len(strategie)} events")
    for e in strategie[:3]:
        print(f"  {e['entity']} | {e['date']} | {e['text'][:60]}...")

    print("\nModule 2 — graph_query.py DONE")