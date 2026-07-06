import sys
sys.path.insert(0, ".")
from datetime import datetime
from typing import List, Optional
from src.graph.event_graph import EventGraph
from src.graph.graph_query import GraphQuery


class TemporalRetriever:
    """
    Temporal retrieval engine.
    Retrieves events filtered by time window and entity.
    Ranks results by recency and confidence score.
    """

    def __init__(self, graph: EventGraph):
        self.graph = graph
        self.query_engine = GraphQuery(graph)

    def retrieve_by_entity(
        self,
        entity: str,
        max_results: int = 5,
        min_confidence: float = 0.3
    ) -> List[dict]:
        """
        Retrieve all events for a specific entity.
        Filtered by minimum confidence score.
        Sorted by date descending (most recent first).
        """
        timeline = self.graph.get_entity_timeline(entity)

        filtered = [
            e for e in timeline
            if e.get("confidence", 0) >= min_confidence
        ]

        filtered.sort(key=lambda x: x.get("published", ""), reverse=True)

        return filtered[:max_results]

    def retrieve_recent(
        self,
        days: int = 7,
        entity: Optional[str] = None,
        max_results: int = 10
    ) -> List[dict]:
        """
        Retrieve events from the last N days.
        Optionally filtered by entity.
        """
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_str = cutoff.isoformat()

        results = []
        for node_id in self.graph.graph.nodes:
            node = self.graph.graph.nodes[node_id]
            published = node.get("published", "")

            if published < cutoff_str:
                continue

            if entity and node.get("entity", "") != entity:
                continue

            results.append({
                "node_id": node_id,
                "entity": node.get("entity", ""),
                "fact_type": node.get("fact_type", ""),
                "published": published,
                "text": node.get("text", "")[:200],
                "confidence": node.get("confidence", 0),
                "source": node.get("source", "")
            })

        results.sort(key=lambda x: x.get("published", ""), reverse=True)
        return results[:max_results]

    def retrieve_by_fact_type(
        self,
        fact_type: str,
        max_results: int = 10
    ) -> List[dict]:
        """
        Retrieve all events of a specific fact type.
        fact_type: nomination, resultat_financier, strategie, marche, produit, general
        """
        return self.query_engine.search_by_fact_type(fact_type)[:max_results]

    def retrieve_context_for_query(
        self,
        query: str,
        max_results: int = 5
    ) -> List[dict]:
        """
        Retrieve the most relevant temporal context for a natural language query.
        Detects entity and fact type from query keywords.
        Returns ranked results by relevance and recency.
        """
        entity_keywords = {
            "Apple": ["apple", "iphone", "ipad", "mac", "macos"],
            "Google": ["google", "alphabet", "android", "chrome", "gemini"],
            "Microsoft": ["microsoft", "windows", "azure", "copilot", "bing"],
            "Amazon": ["amazon", "aws", "kindle", "prime"],
            "Samsung": ["samsung", "galaxy"],
            "Meta": ["meta", "facebook", "instagram", "whatsapp", "threads"],
            "Airbus": ["airbus", "a320", "a350", "boeing"]
        }

        fact_keywords = {
            "resultat_financier": ["résultat", "bénéfice", "chiffre", "revenu", "profit", "perte", "marge"],
            "strategie": ["stratégie", "plan", "acquisition", "fusion", "partenariat", "investissement"],
            "nomination": ["nomination", "pdg", "ceo", "directeur", "président", "nommé"],
            "produit": ["produit", "lancement", "annonce", "nouveau", "version"],
            "marche": ["marché", "concurrent", "part", "secteur", "industrie"]
        }

        query_lower = query.lower()

        detected_entity = None
        for entity, keywords in entity_keywords.items():
            if any(kw in query_lower for kw in keywords):
                detected_entity = entity
                break

        detected_fact_type = None
        for fact_type, keywords in fact_keywords.items():
            if any(kw in query_lower for kw in keywords):
                detected_fact_type = fact_type
                break

        print(f"  Detected entity   : {detected_entity or 'general'}")
        print(f"  Detected fact type: {detected_fact_type or 'all'}")

        if detected_entity:
            results = self.retrieve_by_entity(detected_entity, max_results=max_results)
        elif detected_fact_type:
            results = self.retrieve_by_fact_type(detected_fact_type, max_results=max_results)
        else:
            results = self.retrieve_recent(days=7, max_results=max_results)

        return results


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all
    from src.graph.event_graph import EventGraph

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    retriever = TemporalRetriever(graph)

    print("=== Test 1: retrieve by entity ===")
    results = retriever.retrieve_by_entity("Apple", max_results=3)
    print(f"Apple events: {len(results)}")
    for r in results:
        print(f"  {r['published']} | {r['fact_type']} | {r['text'][:60]}...")

    print("\n=== Test 2: retrieve recent (7 days) ===")
    results = retriever.retrieve_recent(days=7, max_results=5)
    print(f"Recent events: {len(results)}")
    for r in results:
        print(f"  {r['entity']} | {r['published']} | {r['text'][:60]}...")

    print("\n=== Test 3: retrieve context for query ===")
    queries = [
        "Quels sont les derniers resultats financiers d Apple ?",
        "Quelle est la strategie de Google ?",
        "Quelles sont les nominations recentes ?"
    ]
    for query in queries:
        print(f"\nQuery: {query}")
        results = retriever.retrieve_context_for_query(query, max_results=3)
        print(f"Results: {len(results)}")
        for r in results:
            print(f"  {r.get('entity', '')} | {r.get('published', '')} | {r.get('text', '')[:60]}...")

    print("\nModule 3 — temporal_retriever.py DONE")