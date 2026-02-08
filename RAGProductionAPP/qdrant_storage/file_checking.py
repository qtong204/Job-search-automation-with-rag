from vector_db import QdrantStorage

storage = QdrantStorage()

# scroll() returns a tuple: (points, next_page)
all_vectors, _ = storage.client.scroll(
    collection_name=storage.collection,
    limit=1000
)

for point in all_vectors:
    payload = getattr(point, "payload", {}) or {}
    text = payload.get("text", "")
    source = payload.get("source", "")
    print(f"Source: {source}\nText:\n{text}\n---")