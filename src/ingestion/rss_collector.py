import feedparser
import pandas as pd
from datetime import datetime

RSS_FEEDS = {
    "bfm_business": "https://www.bfmtv.com/rss/economie/entreprises/",
    "bfm_tech": "https://www.bfmtv.com/rss/tech/",
}

def collect_articles(max_per_feed=30) -> pd.DataFrame:
    """Collecte les articles depuis les flux RSS avec timestamp."""
    articles = []
    for source, url in RSS_FEEDS.items():
        print(f"Collecting from {source}...")
        feed = feedparser.parse(url)
        for entry in feed.entries[:max_per_feed]:
            # Extraction date publiée
            published = entry.get("published", "")
            try:
                pub_date = datetime(*entry.published_parsed[:6])
            except:
                pub_date = datetime.now()

            articles.append({
                "source": source,
                "title": entry.get("title", ""),
                "summary": entry.get("summary", ""),
                "published": pub_date,
                "text": entry.get("title", "") + " " + entry.get("summary", ""),
                "url": entry.get("link", "")
            })

    df = pd.DataFrame(articles)
    df = df.sort_values("published", ascending=False).reset_index(drop=True)
    print(f"Collected: {len(df)} articles")
    return df

if __name__ == "__main__":
    df = collect_articles()
    print(df[["source", "title", "published"]].head(10))  
