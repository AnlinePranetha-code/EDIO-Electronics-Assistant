
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CHUNKS_FILE = BASE_DIR / "data" / "final_chunks.jsonl"

search_terms = [
    "series connection",
    "series circuit",
    "PN junction",
    "depletion region",
    "transistor operation",
    "bipolar junction transistor",
    "forward active region",
"base emitter junction",
"collector current",
"transistor operation",
"4.2 The Bipolar Junction Transistor"
]

with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file]

for term in search_terms:
    print("\n" + "=" * 70)
    print("SEARCH TERM:", term)
    print("=" * 70)

    matches = []

    for chunk in chunks:
        if term.lower() in chunk["text"].lower():
            matches.append(chunk)

    for chunk in matches[:8]:
        print("\nTextbook:", chunk["source"])
        print("PDF Page:", chunk["page"])
        print("Chunk ID:", chunk["chunk_id"])
        print("Content:", chunk["text"][:350])
