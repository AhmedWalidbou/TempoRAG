import re
from datetime import datetime
import sys
sys.path.append(".")
from src.ingestion.temporal_parser import TemporalChunk

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> list[str]:
    """Découpe le texte en chunks avec overlap et sentence boundary detection."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end < len(text):
            boundary = text.rfind(".", start, end)
            if boundary != -1:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk and len(chunk) > 20:
            chunks.append(chunk)
        start = end - overlap
    return chunks

def chunk_temporal(tc: TemporalChunk) -> list[dict]:
    """
    Découpe un TemporalChunk en sous-chunks.
    Chaque sous-chunk conserve TOUTES les métadonnées temporelles.
    """
    raw_chunks = chunk_text(tc.text)
    result = []
    for i, chunk_text_str in enumerate(raw_chunks):
        result.append({
            "text": chunk_text_str,
            "source": tc.source,
            "published": tc.published.isoformat(),
            "entity": tc.entity,
            "fact_type": tc.fact_type,
            "valid_from": tc.valid_from.isoformat(),
            "valid_until": tc.valid_until.isoformat(),
            "confidence": tc.confidence,
            "url": tc.url,
            "chunk_index": i
        })
    return result

def chunk_all(temporal_chunks: list[TemporalChunk]) -> list[dict]:
    """Découpe tous les TemporalChunks."""
    all_chunks = []
    for tc in temporal_chunks:
        chunks = chunk_temporal(tc)
        all_chunks.extend(chunks)

    # Deduplication
    seen = set()
    unique_chunks = []
    for c in all_chunks:
        if c["text"] not in seen:
            seen.add(c["text"])
            unique_chunks.append(c)

    print(f"Total chunks: {len(all_chunks)} → after dedup: {len(unique_chunks)}")
    return unique_chunks

if __name__ == "__main__":
    import sys
    sys.path.append(".")
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles

    df = collect_articles()
    temporal_chunks = parse_articles(df)
    chunks = chunk_all(temporal_chunks)

    print(f"\nSample chunk:")
    print(f"  Text     : {chunks[0]['text'][:80]}...")
    print(f"  Entity   : {chunks[0]['entity']}")
    print(f"  Fact type: {chunks[0]['fact_type']}")
    print(f"  Published: {chunks[0]['published']}")
    print(f"  Valid until: {chunks[0]['valid_until']}")
    print(f"  Confidence : {chunks[0]['confidence']}")