
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "final_chunks.jsonl"



def tokenize(text):
    text = text.lower()

    # Preserve common technical identifiers and words
    return re.findall(
        r"[a-z]+[0-9]+[a-z0-9]*|[0-9]+[a-z]+[a-z0-9]*|[a-z]+|[0-9]+",
        text
    )



def main():
    print("Loading textbook chunks...")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]

    print("Total chunks:", len(chunks))

    # Tokenize all textbook chunks
    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    # Build BM25 index
    print("\nBuilding BM25 index...")

    bm25 = BM25Okapi(tokenized_corpus)

    print("BM25 index created!")

    # Ask a question
    question = "What is Ohm's law?"

    print("\nQuestion:", question)

    query_tokens = tokenize(question)

    # Calculate BM25 scores
    scores = bm25.get_scores(query_tokens)

    # Get the top 5 results
    top_indices = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True
    )[:5]

    print("\nTop 5 BM25 Results:")

    for rank, index in enumerate(top_indices, start=1):
        chunk = chunks[index]

        print("\n------------------------------")
        print("Rank:", rank)
        print("Textbook:", chunk["source"])
        print("PDF Page:", chunk["page"])
        print("Chunk ID:", chunk["chunk_id"])
        print("BM25 Score:", round(float(scores[index]), 4))
        print("Content:", chunk["text"][:500])


if __name__ == "__main__":
    main()
