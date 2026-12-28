# 🕒 TempoRAG

**Retrieval that knows when a fact was true.**

![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agents-1C3C3C)

A standard RAG system treats a 2020 article and today's news the same way. TempoRAG dates each fact, gives it a validity period, links events about the same company over time, and looks for statements that contradict each other.

## Architecture

```mermaid
flowchart LR
    RSS[RSS feeds<br/>BFM Business, BFM Tech] --> P[Temporal parser<br/>entity, type, validity]
    P --> G[(Event graph<br/>NetworkX)]
    G --> TA[Temporal agent<br/>parse, retrieve, answer]
    G --> CA[Contradiction agent<br/>load, analyse, report]
    Q[Question] --> TA --> ANS[Dated answer]
    CA --> REP[Report per company]
```

## How it works

**1. Every fact gets a lifetime.** The parser detects the company and the type of fact, then sets how long it should stay valid:

| Fact type | Valid for | Example |
|---|---|---|
| Appointment (`nomination`) | 365 days | New CEO |
| Strategy (`strategie`) | 180 days | Acquisition, partnership |
| Product (`produit`) | 180 days | Launch, update |
| Financial result (`resultat_financier`) | 90 days | Quarterly earnings |
| General (`general`) | 30 days | Other news |
| Market (`marche`) | 1 day | Share price move |

Confidence starts at 1.0 and decreases with the age of the article.

**2. Events form a graph.** Consecutive events about the same company are linked: `EVOLUE_VERS` (evolves into) when the type is the same, `PRECEDE` otherwise.

**3. Two LangGraph agents use it.** One answers questions from the most recent matching events and cites their dates. The other asks an LLM to find contradictions between a company's events, with a severity level.

## Sample run

One collection produced 60 articles, 122 events and 114 links between them.

![Event graph](data/event_graph.png)

These numbers show that the pipeline works. They do not measure answer quality.

## Quick start

```bash
git clone https://github.com/AhmedWalidbou/TempoRAG.git
cd TempoRAG
conda create -n temporag python=3.11 -y
conda activate temporag
pip install -r requirements.txt
```

```bash
# Collect the news, build the graph and draw it (no API key needed)
python src/graph/pipeline_module2.py
```

The two agents need a `.env` file with `MISTRAL_API_KEY=your_key_here`:

```bash
python src/agents/temporal_agent.py
python src/agents/contradiction_agent.py
```

## Project layout

| Path | Content |
|---|---|
| `src/ingestion/` | RSS collection, temporal parsing, chunking |
| `src/graph/` | Event graph, queries, visualisation |
| `src/retrieval/` | Temporal retrieval, Qdrant storage |
| `src/agents/` | Question-answering and contradiction agents |

## Known limits

- **The benefit of time is not measured.** There is no comparison yet with a RAG system that ignores dates.
- **Retrieval by the agent uses keywords and recency.** Chunks can be embedded in Qdrant, but the agent does not search there yet.
- **Company and fact type come from keyword lists**, so an unknown company is filed under `general`.
- **Contradiction search covers the first six events** of a company. Its findings are reported, not written back to the graph.

## Next steps

1. Build a set of dated questions and compare against a time-blind baseline.
2. Combine vector search with the validity period in the agent.
3. Replace the keyword lists with a named-entity model.
