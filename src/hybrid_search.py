# import os
# from dotenv import load_dotenv
# from google import genai

# import json
# import re
# from pathlib import Path

# import chromadb
# from rank_bm25 import BM25Okapi
# from sentence_transformers import SentenceTransformer, CrossEncoder

# import time
# from google.genai.errors import ServerError
# from numerical_solver import extract_values, solve_question

# BASE_DIR = Path(__file__).resolve().parent.parent

# CHUNKS_FILE = BASE_DIR / "data" / "final_chunks.jsonl"
# DB_PATH = BASE_DIR / "data" / "chroma_db"

# MODEL_NAME = "BAAI/bge-small-en-v1.5"
# TOP_K = 15
# RRF_K = 60

# BASE_DIR = Path(__file__).resolve().parent.parent
# load_dotenv(BASE_DIR / ".env")

# api_key = os.getenv("GEMINI_API_KEY")

# if not api_key:
#     raise ValueError("GEMINI_API_KEY not found in .env file")
# INPUT_FILE = BASE_DIR / "data" / "final_chunks.jsonl"
# DB_PATH = BASE_DIR / "data" / "chroma_db"

# MODEL_NAME = "BAAI/bge-small-en-v1.5"

# TOP_K = 15
# RRF_K = 60


import os
import json
import re
import time

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError

import streamlit as st
import chromadb

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder

from numerical_solver import extract_values, solve_question


# Project configuration
BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_FILE = BASE_DIR / "data" / "final_chunks.jsonl"
DB_PATH = BASE_DIR / "data" / "chroma_db"

MODEL_NAME = "BAAI/bge-small-en-v1.5"

TOP_K = 15
RRF_K = 60


# Gemini configuration
load_dotenv(BASE_DIR / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

def tokenize(text):
    text = text.lower()

    return re.findall(
        r"[a-z]+[0-9]+[a-z0-9]*|[0-9]+[a-z]+[a-z0-9]*|[a-z]+|[0-9]+",
        text
    )

@st.cache_resource
def load_resources():

    print("Loading textbook resources...")

    # Load chunks
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]

    chunk_lookup = {
        str(chunk["chunk_id"]): chunk
        for chunk in chunks
    }

    # Load BM25 index
    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(tokenized_corpus)

    # Load embedding model
    model = SentenceTransformer(MODEL_NAME)

    # Connect to ChromaDB
    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_collection(
        name="electronics_textbooks"
    )

    # Load reranker
    reranker = CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    print("All resources loaded successfully!")

    return chunks, chunk_lookup, bm25, model, collection, reranker


def reciprocal_rank_fusion(vector_results, bm25_results):
    fused_scores = {}

    # Add vector search rankings
    for rank, chunk_id in enumerate(vector_results, start=1):
        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0)
            + 1 / (RRF_K + rank)
        )

    # Add BM25 rankings
    for rank, chunk_id in enumerate(bm25_results, start=1):
        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0)
            + 1 / (RRF_K + rank)
        )

    return sorted(
        fused_scores,
        key=lambda chunk_id: fused_scores[chunk_id],
        reverse=True
    )
def calculate_rrf_score(chunk_id, vector_ids, bm25_ids):
    score = 0

    if chunk_id in vector_ids:
        score += 1 / (RRF_K + vector_ids.index(chunk_id) + 1)

    if chunk_id in bm25_ids:
        score += 1 / (RRF_K + bm25_ids.index(chunk_id) + 1)

    return score
def generate_answer(question, top_5_results, chunk_lookup):

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    # Prepare textbook context
    context = ""

    for rank, (chunk_id, score) in enumerate(top_5_results, start=1):
        chunk = chunk_lookup[chunk_id]

        context += f"""
        Source {rank}:
        Textbook: {chunk['source']}
        PDF Page: {chunk['page']}
        Content:
        {chunk['text']}

        -------------------------
        """

    prompt = f"""
    You are an Electronics Textbook Assistant for diploma
    and engineering students.

    Answer the student's question using ONLY the textbook
    context provided below.

    Rules:
    1. Explain in simple, student-friendly language.
    2. Do not invent facts or formulas.
    3. If the context does not contain enough information,
       clearly say that the answer could not be found
       in the provided textbooks.
    4. Include textbook filename and PDF page number
       for every important piece of information.
    5. Preserve the meaning of textbook formulas.
    6. Use clear steps for numerical questions.
    7. Do not create fake citations.

    TEXTBOOK CONTEXT:
    {context}

    STUDENT QUESTION:
    {question}

    ANSWER:
    """

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )

            return response.text

        except ServerError as error:
            if attempt == 2:
                raise

            wait_time = 2 ** (attempt + 1)

            print(f"Gemini temporarily unavailable. Retrying in {wait_time} seconds...")
            time.sleep(wait_time)
def get_answer(question):

    # 1. Load textbook chunks
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]

    chunk_lookup = {
        str(chunk["chunk_id"]): chunk
        for chunk in chunks
    }

    # 2. Load embedding model and database
    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_collection(
        name="electronics_textbooks"
    )

    # 3. Load BM25
    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(tokenized_corpus)

    # 4. Load reranker
    reranker = CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    # 5. Vector retrieval
    query_embedding = model.encode(
        [question],
        normalize_embeddings=True
    )

    vector_data = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=TOP_K
    )

    vector_ids = vector_data["ids"][0]

    # 6. BM25 retrieval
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

    # 7. Hybrid retrieval
    hybrid_ids = reciprocal_rank_fusion(
        vector_ids,
        bm25_ids
    )[:TOP_K]

    # 8. Reranking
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

    top_5_results = ranked_results[:5]

    # 9. Numerical or theory question
    extracted_values = extract_values(question)

    known_count = sum(
        value is not None
        for value in extracted_values.values()
    )

    numerical_keywords = [
        "calculate", "find", "determine", "compute", "solve"
    ]

    is_numerical = (
        known_count == 2
        and any(word in question.lower() for word in numerical_keywords)
    )

    if is_numerical:
        answer = solve_question(question)
    else:
        answer = generate_answer(
            question,
            top_5_results,
            chunk_lookup
        )

    # 10. Prepare source references
    references = []

    for chunk_id, score in top_5_results:
        chunk = chunk_lookup[chunk_id]

        references.append({
            "textbook": chunk["source"],
            "page": chunk["page"],
            "content": chunk["text"],
            "score": float(score)
        })

    return answer, references, is_numerical
def main():
    # Load textbook chunks
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]

    print("Loaded chunks:", len(chunks))

    # Create BM25 index
    print("\nBuilding BM25 index...")

    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(tokenized_corpus)

    # Load embedding model and vector database
    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=str(DB_PATH))

    collection = client.get_collection(
        name="electronics_textbooks"
    )

    # User question
    question = input("\nAsk your electronics question: ")

    print("\nQuestion:", question)

    # Vector search: retrieve top 15
    query_embedding = model.encode(
        [question],
        normalize_embeddings=True
    )

    vector_data = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=TOP_K
    )

    vector_ids = vector_data["ids"][0]

    # BM25 search: retrieve top 15
    query_tokens = tokenize(question)

    bm25_scores = bm25.get_scores(query_tokens)

    bm25_indices = sorted(
        range(len(bm25_scores)),
        key=lambda i: bm25_scores[i],
        reverse=True
    )[:TOP_K]

    bm25_ids = [
        str(chunks[index]["chunk_id"])
        for index in bm25_indices
    ]

    # Combine rankings using RRF
    hybrid_ids = reciprocal_rank_fusion(
        vector_ids,
        bm25_ids
    )
    # Keep only the top 15 unique candidates
    hybrid_ids = hybrid_ids[:15]
    # Map chunk IDs to their original data
    chunk_lookup = {
        str(chunk["chunk_id"]): chunk
        for chunk in chunks
    }
    
            # Load Cross-Encoder reranker
    print("\nLoading reranker model...")

    reranker = CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    # Prepare question and candidate text pairs
    pairs = [
        (question, chunk_lookup[chunk_id]["text"])
        for chunk_id in hybrid_ids
    ]

    # Calculate relevance scores
    rerank_scores = reranker.predict(pairs)

    # Combine IDs with their scores
    ranked_results = sorted(
        zip(hybrid_ids, rerank_scores),
        key=lambda x: x[1],
        reverse=True
    )

    
    # Select the best 5 results
    top_5_results = ranked_results[:5]

    # Check whether this is a numerical question
    extracted_values = extract_values(question)

    known_count = sum(
        value is not None
        for value in extracted_values.values()
    )

    numerical_keywords = [
        "calculate",
        "find",
        "determine",
        "compute",
        "solve"
    ]

    is_numerical = (
        known_count == 2
        and any(word in question.lower() for word in numerical_keywords)
    )

    if is_numerical:

        print("\nNumerical question detected!")
        print("Extracted values:", extracted_values)

        result = solve_question(question)

        print("\n========== SYMPY NUMERICAL ANSWER ==========")

        if isinstance(result, dict):
            print("Formula:", result["formula"])
            print("Unknown:", result["unknown"])
            print("Substitutions:", result["substitutions"])
            print("Exact Answer:", result["answer"])
            print("Decimal Answer:", result["decimal_answer"])
        else:
            print(result)

        print("\nRetrieved textbook references:")
        for rank, (chunk_id, score) in enumerate(top_5_results, start=1):
            chunk = chunk_lookup[chunk_id]
            print(
                f"{rank}. {chunk['source']} - PDF Page {chunk['page']}"
            )

        print("============================================")

    else:

        print("\nTheory question detected!")
        print("\nGenerating answer using Gemini...")

        answer = generate_answer(
            question,
            top_5_results,
            chunk_lookup
        )

        print("\n========== GEMINI ANSWER ==========")
        print(answer)
        print("===================================")


    for rank, (chunk_id, score) in enumerate(top_5_results, start=1):

        chunk = chunk_lookup[chunk_id]

        print("\n------------------------------")
        print("Rank:", rank)
        print("Textbook:", chunk["source"])
        print("PDF Page:", chunk["page"])
        print("Chunk ID:", chunk_id)
        print("Reranker Score:", round(float(score), 4))
        print("Content:", chunk["text"][:400])
   

    for rank, chunk_id in enumerate(hybrid_ids, start=1):
        chunk = chunk_lookup[chunk_id]

        print("\n------------------------------")
        print("Rank:", rank)
        print("Textbook:", chunk["source"])
        print("PDF Page:", chunk["page"])
        print("Chunk ID:", chunk_id)
        print(
    "RRF Score:",
    round(calculate_rrf_score(chunk_id, vector_ids, bm25_ids), 6)
)
        print("Content:", chunk["text"][:400])


if __name__ == "__main__":
    main()
