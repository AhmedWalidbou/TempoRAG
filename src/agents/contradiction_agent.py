import sys
sys.path.insert(0, ".")
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from src.graph.event_graph import EventGraph
from src.graph.graph_query import GraphQuery
import os
from dotenv import load_dotenv

load_dotenv()

try:
    from mistralai import Mistral as MistralClient
except ImportError:
    from mistralai.client import MistralClient


class ContradictionState(TypedDict):
    entity: str
    events: List[dict]
    contradictions: List[dict]
    report: str
    total_checked: int


def build_contradiction_agent(graph: EventGraph) -> StateGraph:
    """
    Build the contradiction detection agent.
    Loader -> Analyzer -> Reporter -> END
    """

    api_key = os.getenv("MISTRAL_API_KEY")
    client = MistralClient(api_key=api_key)
    query_engine = GraphQuery(graph)

    def loader_node(state: ContradictionState) -> ContradictionState:
        """
        Load all events for the given entity.
        """
        print(f"\n[ContradictionAgent] Loading events for: {state['entity']}")

        evolution = query_engine.get_entity_evolution(state["entity"])
        events = evolution.get("events", [])

        print(f"  Events loaded: {len(events)}")

        return {
            **state,
            "events": events,
            "total_checked": len(events)
        }

    def analyzer_node(state: ContradictionState) -> ContradictionState:
        """
        Detect contradictions between events using Mistral.
        Compare pairs of events and flag inconsistencies.
        """
        print(f"\n[ContradictionAgent] Analyzing {len(state['events'])} events for contradictions...")

        events = state["events"]
        contradictions = []

        if len(events) < 2:
            print("  Not enough events to compare.")
            return {**state, "contradictions": []}

        events_text = "\n\n".join([
            f"Event {i+1} [{e.get('date', '')}] {e.get('fact_type', '')}:\n{e.get('text', '')[:200]}"
            for i, e in enumerate(events[:6])
        ])

        prompt = f"""Tu es un expert en detection de contradictions dans des articles financiers et technologiques.

Analyse ces evenements concernant {state['entity']} et identifie les contradictions ou incoherences.

Une contradiction existe quand deux evenements affirment des choses incompatibles sur le meme sujet.

Evenements:
{events_text}

Reponds en JSON avec ce format exact:
{{
  "contradictions": [
    {{
      "event_1_index": 1,
      "event_2_index": 2,
      "type": "factuelle|temporelle|strategique",
      "description": "Description de la contradiction",
      "severity": "high|medium|low"
    }}
  ],
  "summary": "Resume global"
}}

Si aucune contradiction: {{"contradictions": [], "summary": "Aucune contradiction detectee"}}

JSON:"""

        response = client.chat.complete(
            model="mistral-small-latest",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=800
        )

        raw = response.choices[0].message.content.strip()

        try:
            import json
            import re
            json_match = re.search(r'\{.*\}', raw, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                contradictions = result.get("contradictions", [])
                print(f"  Contradictions found: {len(contradictions)}")
            else:
                contradictions = []
        except Exception:
            contradictions = []

        return {**state, "contradictions": contradictions}

    def reporter_node(state: ContradictionState) -> ContradictionState:
        """
        Generate a contradiction report.
        """
        print(f"\n[ContradictionAgent] Generating report...")

        entity = state["entity"]
        contradictions = state["contradictions"]
        total = state["total_checked"]

        if not contradictions:
            report = f"Contradiction Analysis Report — {entity}\n"
            report += f"{'='*50}\n"
            report += f"Events analyzed : {total}\n"
            report += f"Contradictions  : 0\n"
            report += f"Status          : CONSISTENT\n"
            report += f"Summary         : No contradictions detected in {entity} events."
        else:
            report = f"Contradiction Analysis Report — {entity}\n"
            report += f"{'='*50}\n"
            report += f"Events analyzed : {total}\n"
            report += f"Contradictions  : {len(contradictions)}\n"
            report += f"Status          : INCONSISTENT\n\n"
            report += "Detected contradictions:\n"

            for i, c in enumerate(contradictions):
                report += f"\n[{i+1}] Type: {c.get('type', 'unknown')} | Severity: {c.get('severity', 'unknown')}\n"
                report += f"     {c.get('description', '')}\n"

        print(f"  Report generated ({len(report)} chars)")
        return {**state, "report": report}

    graph_builder = StateGraph(ContradictionState)
    graph_builder.add_node("loader", loader_node)
    graph_builder.add_node("analyzer", analyzer_node)
    graph_builder.add_node("reporter", reporter_node)
    graph_builder.set_entry_point("loader")
    graph_builder.add_edge("loader", "analyzer")
    graph_builder.add_edge("analyzer", "reporter")
    graph_builder.add_edge("reporter", END)

    return graph_builder.compile()


if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    df = collect_articles()
    chunks = parse_articles(df)
    chunks = chunk_all(chunks)

    graph = EventGraph()
    graph.build_from_chunks(chunks)

    agent = build_contradiction_agent(graph)

    entities = ["Apple", "Microsoft", "Amazon"]

    for entity in entities:
        print(f"\n{'='*60}")
        print(f"Checking contradictions for: {entity}")

        result = agent.invoke({
            "entity": entity,
            "events": [],
            "contradictions": [],
            "report": "",
            "total_checked": 0
        })

        print(f"\n{result['report']}")

    print("\nModule 4 — contradiction_agent.py DONE")  
