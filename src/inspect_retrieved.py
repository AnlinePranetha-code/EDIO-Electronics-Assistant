
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CHUNKS_FILE = BASE_DIR / "data" / "final_chunks.jsonl"

# Top-5 chunk IDs from improved retrieval
retrieved_ids = {
    653, 196, 204, 626, 289,
    260, 231, 818, 10,
    249, 304, 302, 181, 5,
    248, 251,
    202, 222, 240, 321,
    262, 261, 275, 264,
    856, 915, 801, 794, 844,
    908, 825, 847, 889, 806,
    1212, 1168, 1222, 913, 1042
}

with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file]

print("\nINSPECTING IMPROVED RETRIEVAL RESULTS\n")

for chunk in chunks:
    if int(chunk["chunk_id"]) in retrieved_ids:
        print("\n" + "-" * 65)
        print("Chunk ID:", chunk["chunk_id"])
        print("Textbook:", chunk["source"])
        print("PDF Page:", chunk["page"])
        print("Content:")
        print(chunk["text"][:500])
