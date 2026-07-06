import sys
sys.path.insert(0, ".")
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from src.retrieval.temporal_retriever import TemporalRetriever
from src.graph.event_graph import EventGraph
import os
from dotenv import load_dotenv

load_dotenv()

try:
    from mistralai import Mistral as MistralClient
except ImportError:
    from mistralai.client import MistralClient


class TemporalAgentState(TypedDict):
    query: str
    detected_entity: Optional[str]
    detected_fact_type: Optional[str]
    retrieved_events: List[dict]
    answer: str
    confidence: float
    sources: List[str]
    iteration: int


def build_temporal_agent(retriever: TemporalRetriever) -> StateGraph:
    """
    Build the temporal agent LangGraph pipeline.
    Parser -> Retriever -> Generator -> END
    """

    api_key = os.getenv("MISTRAL_API_KEY")
    client = MistralClient(api_key=api_key)

    ENTITY_KEYWORDS = {
        "Apple": ["apple", "iphone", "ipad", "mac", "macos"],
        "Google": ["google", "alphabet", "android", "chrome", "gemini"],
        "Microsoft": ["microsoft", "windows", "azure", "copilot", "bing"],
        "Amazon": ["amazon", "aws", "kindle", "prime"],
        "Samsung": ["samsung", "galaxy"],
        "Meta": ["meta", "facebook", "instagram", "whatsapp", "threads"],
        "Airbus": ["airbus", "a320", "a350"]
    }

    FACT_KEYWORDS = {
        "resultat_financier": ["resultat", "benefice", "chiffre", "revenu", "profit", "perte", "marge"],
        "strategie": ["strategie", "plan", "acquisition", "fusion", "partenariat", "investissement"],
        "nomination": ["nomination", "pdg", "ceo", "directeur", "president", "nomme"],
        "produit": ["produit", "lancement", "annonce", "nouveau", "version"],
        "marche": ["marche", "concurrent", "part", "secteur", "industrie"]
    }

    def parser_node(state: TemporalAgentState) -> TemporalAgentState:
        print(f"\n[TemporalAgent] Parsing query: {state['query']}")
        query_lower = state["query"].lower()

        detected_entity = None
        for entity, keywords in ENTITY_KEYWORDS.items():
            if any(kw in query_lower for kw in keywords):
                detected_entity = entity
                break

        detected_fact_type = None
        for fact_type, keywords in FACT_KEYWORDS.items():
            if any(kw in query_lower for kw in keywords):
                detected_fact_type = fact_type
                break

        print(f"  Entity    : {detected_entity or 'general'}")
        print(f"  Fact type : {detected_fact_type or 'all'}")

        return {
            **state,
            "detected_entity": detected_entity,
            "detected_fact_type": detected_fact_type
        }

    def retriever_node(state: TemporalAgentState) -> TemporalAgentState:
        print(f"\n[TemporalAgent] Retrieving events...")

        events = retriever.retrieve_context_for_query(
            state["query"],
            max_results=5
        )

        sources = list(set([e.get("source", "") for e in events if e.get("source")]))
        confidence = sum(e.get("confidence", 0) for e in events) / len(events) if events else 0

        print(f"  Retrieved : {len(events)} events")
        print(f"  Confidence: {confidence:.2f}")

        return {
            **state,
            "retrieved_events": events,
            "sources": sources,
            "confidence": round(confidence, 2)
        }

    def generator_node(state: TemporalAgentState) -> TemporalAgentState:
        print(f"\n[TemporalAgent] Generating answer...")

        events = state["retrieved_events"]

        if not events:
            return {**state, "answer": "Aucun evenement recent trouve pour cette requete."}

        context = "\n\n".join([
            f"[{e.get('published', '')}] {e.get('entity', '')} | {e.get('fact_type', '')}\n{e.get('text', '')[:300]}"
            for e in events
        ])

        prompt = f"""Tu es un assistant expert en analyse d evenements financiers et technologiques.
Reponds a la question en te basant sur les evenements temporels fournis.
Mentionne les dates des evenements dans ta reponse.
Reponds dans la meme langue que la question.

Evenements recents:
{context}

Question: {state['query']}

Reponse:"""

        response = client.chat.complete(
            model="mistral-small-latest",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=600
        )

        answer = response.choices[0].message.content.strip()
        print(f"  Answer generated ({len(answer)} chars)")

        return {**state, "answer": answer}

    graph = StateGraph(TemporalAgentState)
    graph.add_node("parser", parser_node)
    graph.add_node("retriever", retriever_node)
    graph.add_node("generator", generator_node)
    graph.set_entry_point("parser")
    graph.add_edge("parser", "retriever")
    graph.add_edge("retriever", "generator")
    graph.add_edge("generator", END)

    return graph.compile()


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    retriever = TemporalRetriever(graph)
    agent = build_temporal_agent(retriever)

    questions = [
        "Quels sont les derniers evenements sur Apple ?",
        "Quelle est la strategie recente de Microsoft ?",
        "Quelles sont les nominations recentes dans la tech ?"
    ]

    for question in questions:
        print(f"\n{'='*60}")
        print(f"Question: {question}")

        result = agent.invoke({
            "query": question,
            "detected_entity": None,
            "detected_fact_type": None,
            "retrieved_events": [],
            "answer": "",
            "confidence": 0.0,
            "sources": [],
            "iteration": 0
        })

        print(f"\nAnswer    : {result['answer'][:300]}...")
        print(f"Confidence: {result['confidence']}")
        print(f"Sources   : {result['sources']}")

    print("\nModule 3 — temporal_agent.py DONE")