
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "final_chunks.jsonl"
DB_PATH = BASE_DIR / "data" / "chroma_db"

# Embedding model
MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Batch size
BATCH_SIZE = 64


def load_chunks():
    chunks = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            chunks.append(json.loads(line))

    return chunks


def main():
    print("Loading textbook chunks...")

    chunks = load_chunks()

    print("Total chunks:", len(chunks))

    # Load embedding model
    print("\nLoading embedding model:", MODEL_NAME)

    model = SentenceTransformer(MODEL_NAME)

    print("Embedding model loaded!")

    # Create persistent ChromaDB client
    client = chromadb.PersistentClient(path=str(DB_PATH))

    # Rebuild collection if it already exists
    collection_name = "electronics_textbooks"

    existing = [
        collection.name for collection in client.list_collections()
    ]

    if collection_name in existing:
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )

    # Generate embeddings and store in batches
    print("\nGenerating embeddings and storing in ChromaDB...")

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]

        texts = [chunk["text"] for chunk in batch]

        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        collection.add(
            ids=[str(chunk["chunk_id"]) for chunk in batch],
            embeddings=embeddings.tolist(),
            documents=texts,
            metadatas=[
                {
                    "source": chunk["source"],
                    "page": chunk["page"],
                    "chunk_id": chunk["chunk_id"]
                }
                for chunk in batch
            ]
        )

        print(
            f"Stored {min(start + BATCH_SIZE, len(chunks))}"
            f" / {len(chunks)} chunks"
        )

    print("\nEmbedding process completed!")
    print("Total vectors stored:", collection.count())
    print("Database location:", DB_PATH)


if __name__ == "__main__":
    main()
