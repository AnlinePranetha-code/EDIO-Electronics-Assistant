
import json
import re
from pathlib import Path

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder


BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_FILE = BASE_DIR / "data" / "final_chunks.jsonl"
QUESTIONS_FILE = BASE_DIR / "evaluation" / "questions.json"
DB_PATH = BASE_DIR / "data" / "chroma_db"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
TOP_K = 15
RRF_K = 60


def tokenize(text):
    text = text.lower()
    return re.findall(
        r"[a-z]+[0-9]+[a-z0-9]*|[0-9]+[a-z]+[a-z0-9]*|[a-z]+|[0-9]+",
        text
    )


def reciprocal_rank_fusion(vector_ids, bm25_ids):
    scores = {}

    for rank, chunk_id in enumerate(vector_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (RRF_K + rank)

    for rank, chunk_id in enumerate(bm25_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (RRF_K + rank)

    return sorted(scores, key=lambda x: scores[x], reverse=True)


def main():

    print("Loading textbook chunks...")

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]

    chunk_lookup = {
        str(chunk["chunk_id"]): chunk
        for chunk in chunks
    }

    print("Total chunks:", len(chunks))

    with open(QUESTIONS_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    print("\nBuilding BM25 index...")

    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(tokenized_corpus)

    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=str(DB_PATH))
    collection = client.get_collection(
        name="electronics_textbooks"
    )

    print("\nLoading reranker...")

    reranker = CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )
    vector_hits = 0
    improved_hits = 0
    total_questions = 0
    for number, item in enumerate(questions, start=1):

        question = item["question"]
        expected_source = item["expected_source"]
        expected_page = item["expected_page"]

        total_questions += 1

        print("\n" + "=" * 65)
        print(f"QUESTION {number}: {question}")
        print("=" * 65)

        # -------------------------
        # 1. VECTOR-ONLY RETRIEVAL
        # -------------------------

        query_embedding = model.encode(
            [question],
            normalize_embeddings=True
        )

        vector_data = collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=5
        )

        vector_ids = vector_data["ids"][0]

        print("\nVECTOR-ONLY TOP 5:")

        for rank, chunk_id in enumerate(vector_ids, start=1):
            chunk = chunk_lookup[str(chunk_id)]

            print(
                f"{rank}. {chunk['source']} | "
                f"PDF Page: {chunk['page']} | "
                f"Chunk: {chunk_id}"
            )
                # Check whether expected page appears in vector top 5
        vector_hit = any(
            chunk_lookup[str(chunk_id)]["source"] == expected_source
            and chunk_lookup[str(chunk_id)]["page"] == expected_page
            for chunk_id in vector_ids
        )

        if vector_hit:
            vector_hits += 1

        # -------------------------
        # 2. BM25 RETRIEVAL
        # -------------------------

        bm25_scores = bm25.get_scores(tokenize(question))

        bm25_indices = sorted(
            range(len(bm25_scores)),
            key=lambda i: bm25_scores[i],
            reverse=True
        )[:TOP_K]

        bm25_ids = [
            str(chunks[index]["chunk_id"])
            for index in bm25_indices
        ]
        

        # -------------------------
        # 3. HYBRID RETRIEVAL
        # -------------------------

        vector_data_15 = collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=TOP_K
        )

        vector_ids_15 = vector_data_15["ids"][0]

        hybrid_ids = reciprocal_rank_fusion(
            vector_ids_15,
            bm25_ids
        )[:TOP_K]

        # -------------------------
        # 4. CROSS-ENCODER RERANKING
        # -------------------------

        pairs = [
            (question, chunk_lookup[chunk_id]["text"])
            for chunk_id in hybrid_ids
        ]

        scores = reranker.predict(pairs)

        ranked_results = sorted(
            zip(hybrid_ids, scores),
            key=lambda x: x[1],
            reverse=True
        )

        print("\nIMPROVED RETRIEVAL TOP 5:")

        for rank, (chunk_id, score) in enumerate(
            ranked_results[:5], start=1
        ):
            chunk = chunk_lookup[chunk_id]

            print(
                f"{rank}. {chunk['source']} | "
                f"PDF Page: {chunk['page']} | "
                f"Chunk: {chunk_id} | "
                f"Score: {float(score):.4f}"
            )
                # Check whether expected page appears in improved top 5
        improved_hit = any(
            chunk_lookup[chunk_id]["source"] == expected_source
            and chunk_lookup[chunk_id]["page"] == expected_page
            for chunk_id, score in ranked_results[:5]
        )

        if improved_hit:
            improved_hits += 1

        print("\nHIT CHECK:")
        print("Vector-only:", "HIT" if vector_hit else "MISS")
        print("Improved:", "HIT" if improved_hit else "MISS")

        
        print("\n" + "=" * 65)
    print("FINAL RETRIEVAL EVALUATION")
    print("=" * 65)

    vector_rate = (vector_hits / total_questions) * 100
    improved_rate = (improved_hits / total_questions) * 100

    print(f"Total questions: {total_questions}")

    print("\nVECTOR-ONLY:")
    print(f"Hits: {vector_hits}/{total_questions}")
    print(f"Top-5 Hit Rate: {vector_rate:.2f}%")

    print("\nHYBRID + RERANKER:")
    print(f"Hits: {improved_hits}/{total_questions}")
    print(f"Top-5 Hit Rate: {improved_rate:.2f}%")

    print("\nEvaluation completed!")


if __name__ == "__main__":
    main()
