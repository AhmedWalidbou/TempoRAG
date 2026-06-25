import re
from datetime import datetime, timedelta
from dataclasses import dataclass

@dataclass
class TemporalChunk:
    """Un chunk avec toutes ses métadonnées temporelles."""
    text: str
    source: str
    published: datetime
    entity: str
    fact_type: str
    valid_from: datetime
    valid_until: datetime
    confidence: float
    url: str = ""

# Entités financières françaises connues
KNOWN_ENTITIES = [
    "Mistral", "BNP", "Société Générale", "TotalEnergies", "LVMH",
    "Airbus", "Renault", "Stellantis", "Orange", "Danone",
    "AXA", "Crédit Agricole", "Natixis", "Capgemini", "Dassault",
    "Apple", "Google", "Microsoft", "Amazon", "Meta", "OpenAI",
    "Anthropic", "Tesla", "Nvidia", "Samsung"
]

# Types de faits avec durée de validité estimée (en jours)
FACT_TYPES = {
    "nomination": {
        "keywords": ["nommé", "nomination", "PDG", "CEO", "directeur", "président", "recrute"],
        "validity_days": 365
    },
    "resultat_financier": {
        "keywords": ["résultat", "bénéfice", "chiffre d'affaires", "perte", "profit", "milliard", "million"],
        "validity_days": 90
    },
    "strategie": {
        "keywords": ["stratégie", "plan", "objectif", "annonce", "projet", "investissement", "acquisition"],
        "validity_days": 180
    },
    "marche": {
        "keywords": ["marché", "cours", "action", "bourse", "CAC", "indice", "hausse", "baisse"],
        "validity_days": 1
    },
    "produit": {
        "keywords": ["lance", "lancement", "produit", "service", "version", "mise à jour", "nouveau"],
        "validity_days": 180
    },
    "general": {
        "keywords": [],
        "validity_days": 30
    }
}

def extract_entity(text: str) -> str:
    """Extrait l'entité principale du texte."""
    text_lower = text.lower()
    for entity in KNOWN_ENTITIES:
        if entity.lower() in text_lower:
            return entity
    return "general"

def extract_fact_type(text: str) -> str:
    """Détermine le type de fait et sa durée de validité."""
    text_lower = text.lower()
    for fact_type, config in FACT_TYPES.items():
        if fact_type == "general":
            continue
        for keyword in config["keywords"]:
            if keyword in text_lower:
                return fact_type
    return "general"

def estimate_validity(fact_type: str, published: datetime):
    """Estime la durée de validité selon le type de fait."""
    validity_days = FACT_TYPES.get(fact_type, FACT_TYPES["general"])["validity_days"]
    valid_until = published + timedelta(days=validity_days)
    return valid_until

def parse_article(article: dict) -> TemporalChunk:
    """Parse un article et retourne un TemporalChunk enrichi."""
    text = article.get("text", "")
    published = article.get("published", datetime.now())
    source = article.get("source", "unknown")
    url = article.get("url", "")

    entity = extract_entity(text)
    fact_type = extract_fact_type(text)
    valid_until = estimate_validity(fact_type, published)

    # Confidence basée sur la fraîcheur (article récent = confiance élevée)
    days_old = (datetime.now() - published).days
    confidence = max(0.1, 1.0 - (days_old / 365))

    return TemporalChunk(
        text=text,
        source=source,
        published=published,
        entity=entity,
        fact_type=fact_type,
        valid_from=published,
        valid_until=valid_until,
        confidence=round(confidence, 2),
        url=url
    )

def parse_articles(df) -> list[TemporalChunk]:
    """Parse tous les articles d'un DataFrame."""
    chunks = []
    for _, row in df.iterrows():
        chunk = parse_article(row.to_dict())
        chunks.append(chunk)
    print(f"Parsed: {len(chunks)} temporal chunks")
    return chunks

if __name__ == "__main__":
    from rss_collector import collect_articles
    df = collect_articles()
    chunks = parse_articles(df)
    # Affichage des 5 premiers
    for c in chunks[:5]:
        print(f"\n--- {c.entity} | {c.fact_type} | conf={c.confidence}")
        print(f"  Published : {c.published}")
        print(f"  Valid until: {c.valid_until}")
        print(f"  Text: {c.text[:80]}...")  
