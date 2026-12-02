
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data" / "chunks.jsonl"

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file]

short_chunks = [
    chunk for chunk in chunks
    if len(chunk["text"]) < 200
]

print("Total short chunks:", len(short_chunks))

for chunk in short_chunks:
    print("\n------------------------------")
    print("Chunk ID:", chunk["chunk_id"])
    print("Source:", chunk["source"])
    print("Page:", chunk["page"])
    print("Length:", len(chunk["text"]))
    print("Text:", repr(chunk["text"]))
