# TempoRAG

Temporal RAG system with event evolution graph, contradiction detection and LangGraph agents.

---

## Overview

TempoRAG addresses a fundamental problem in RAG systems: knowledge drift. Standard RAG treats all documents equally regardless of their temporal validity. TempoRAG enriches each document with temporal metadata — publication date, validity duration, confidence score — and builds a knowledge graph that tracks how events evolve over time.

---

## Architecture

RSS Feeds (BFM Business, BFM Tech)
      |
      v
[Module 1] Temporal Ingestion
  RSS collector -> Temporal parser -> Chunker -> Qdrant persistent storage
  Each chunk: entity + fact_type + valid_from + valid_until + confidence
      |
      v
[Module 2] Event Evolution Graph (NetworkX)
  122 nodes (events) + 114 edges (temporal relations)
  Relations: PRECEDE, EVOLUE_VERS, CONTREDIT, CONFIRME
  Entities: Apple, Google, Microsoft, Amazon, Samsung, Meta, Airbus
      |
      v
[Module 3] Temporal Retrieval Agent (LangGraph)
  Parser -> Retriever -> Generator
  Detects entity and fact_type from query
  Retrieves most recent relevant events
  Generates answer with temporal context
      |
      v
[Module 4] Contradiction Detection Agent (LangGraph)
  Loader -> Analyzer -> Reporter
  Compares event pairs for inconsistencies
  Generates contradiction report per entity

---

## Modules

| Module | Description | Stack |
|--------|-------------|-------|
| 1 - Temporal Ingestion | RSS collection, entity extraction, fact type detection, validity estimation, Qdrant storage | feedparser, Qdrant, sentence-transformers |
| 2 - Event Evolution Graph | NetworkX DiGraph, temporal relations, entity timeline, PNG visualization | NetworkX, matplotlib |
| 3 - Temporal Retrieval Agent | LangGraph pipeline, query parsing, recency-based retrieval, Mistral generation | LangGraph, Mistral AI |
| 4 - Contradiction Detection | LangGraph pipeline, pairwise event comparison, LLM-as-Judge, severity scoring | LangGraph, Mistral AI |

---

## Results

| Metric | Value |
|--------|-------|
| Articles collected | 60 (real-time RSS) |
| Temporal chunks | 122 deduplicated |
| Graph nodes | 122 events |
| Graph edges | 114 temporal relations |
| Entities tracked | 8 (Apple, Google, Microsoft, Amazon, Samsung, Meta, Airbus, general) |
| Fact types | 6 (nomination, resultat_financier, strategie, marche, produit, general) |

---

## What Makes TempoRAG Unique

Standard RAG systems have no concept of time — a document from 2020 is treated the same as one from today. TempoRAG introduces:

- Temporal metadata on each chunk (valid_from, valid_until, confidence)
- Fact-type aware validity: a product launch is valid 180 days, a nomination 365 days
- Event evolution tracking: how does an entity's situation change over time
- Contradiction detection: are two events about the same entity inconsistent

This pattern is used in production systems at Bloomberg, Palantir and financial data providers.

---

## Temporal Fact Types

| Fact Type | Validity Duration | Examples |
|-----------|------------------|---------|
| nomination | 365 days | CEO appointment, board changes |
| resultat_financier | 90 days | Quarterly earnings, revenue |
| strategie | 180 days | Acquisitions, partnerships |
| marche | 60 days | Market share, competitor moves |
| produit | 180 days | Product launches, updates |
| general | 30 days | General news |

---

## Setup
git clone https://github.com/AhmedWalidbou/TempoRAG
cd TempoRAG
conda create -n temporag python=3.11 -y
conda activate temporag
pip install -r requirements.txt

Create a .env file:
MISTRAL_API_KEY=your_mistral_api_key

Run the full pipeline:
python src/graph/pipeline_module2.py

Run the temporal agent:
python src/agents/temporal_agent.py

Run contradiction detection:
python src/agents/contradiction_agent.py

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Language | Python 3.11 |
| Data Collection | feedparser (RSS) |
| NLP / Embeddings | sentence-transformers |
| Vector Store | Qdrant (persistent) |
| Knowledge Graph | NetworkX |
| Visualization | matplotlib |
| Agents | LangGraph, LangChain |
| LLM | Mistral AI (mistral-small-latest) |
| Temporal Logic | Custom validity estimation |

---

## Author

Ahmed Walid BOUANZOUL — AI Engineer

- GitHub: https://github.com/AhmedWalidbou
- HuggingFace: https://huggingface.co/Walid692
- LinkedIn: https://linkedin.com/in/ahmed-walid-bouanzoul-25648328b  
  
