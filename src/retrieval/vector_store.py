import sys
sys.path.append(".")

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
import os

VECTOR_SIZE = 384
COLLECTION = "temporag"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

def get_client() -> QdrantClient:
    """Retourne un client Qdrant persistant."""
    os.makedirs("data/qdrant_storage", exist_ok=True)
    return QdrantClient(path="data/qdrant_storage")

def get_model() -> SentenceTransformer:
    """Charge le modèle d'embeddings."""
    return SentenceTransformer(MODEL_NAME)

def create_collection(client: QdrantClient):
    """Crée ou reset la collection TempoRAG."""
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION in existing:
        client.delete_collection(COLLECTION)
        print(f"Collection reset: {COLLECTION}")
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
    )
    print(f"Collection created: {COLLECTION}")

def store_chunks(chunks: list[dict], client: QdrantClient, model: SentenceTransformer):
    """Stocke les chunks avec leurs métadonnées temporelles dans Qdrant."""
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True)

    points = [
        PointStruct(
            id=i,
            vector=embeddings[i].tolist(),
            payload={
                "text": chunks[i]["text"],
                "source": chunks[i]["source"],
                "published": chunks[i]["published"],
                "entity": chunks[i]["entity"],
                "fact_type": chunks[i]["fact_type"],
                "valid_from": chunks[i]["valid_from"],
                "valid_until": chunks[i]["valid_until"],
                "confidence": chunks[i]["confidence"],
                "url": chunks[i]["url"],
                "chunk_index": chunks[i]["chunk_index"]
            }
        )
        for i in range(len(chunks))
    ]
    client.upsert(collection_name=COLLECTION, points=points)
    print(f"Stored: {len(points)} chunks in Qdrant")

def get_collection_info(client: QdrantClient):
    """Affiche les infos de la collection."""
    info = client.get_collection(COLLECTION)
    print(f"Collection: {COLLECTION}")
    print(f"  Points count : {info.points_count}")
    print(f"  Status       : {info.status}")

if __name__ == "__main__":
    from src.ingestion.rss_collector import collect_articles
    from src.ingestion.temporal_parser import parse_articles
    from src.ingestion.chunker import chunk_all

    print("=== TempoRAG Vector Store ===")
    df = collect_articles()
    temporal_chunks = parse_articles(df)
    chunks = chunk_all(temporal_chunks)

    client = get_client()
    model = get_model()
    create_collection(client)
    store_chunks(chunks, client, model)
    get_collection_info(client)
    print("=== Module 1 COMPLETE ===")  
