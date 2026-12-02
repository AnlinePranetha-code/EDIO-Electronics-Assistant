
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "chroma_db"

MODEL_NAME = "BAAI/bge-small-en-v1.5"


def main():
    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_collection(
        name="electronics_textbooks"
    )

    question = "What is Ohm's law?"

    print("\nQuestion:", question)

    # Convert the question into an embedding
    query_embedding = model.encode(
        [question],
        normalize_embeddings=True
    )

    # Search for the five most similar chunks
    results = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=5
    )

    print("\nTop 5 Retrieved Results:")

    for i in range(5):
        metadata = results["metadatas"][0][i]
        document = results["documents"][0][i]
        distance = results["distances"][0][i]

        print("\n------------------------------")
        print("Rank:", i + 1)
        print("Textbook:", metadata["source"])
        print("PDF Page:", metadata["page"])
        print("Chunk ID:", metadata["chunk_id"])
        print("Distance:", round(distance, 4))
        print("Content:", document[:500])


if __name__ == "__main__":
    main()
