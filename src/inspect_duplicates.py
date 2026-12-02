
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "raw_pages.jsonl"

with open(DATA_FILE, "r", encoding="utf-8") as file:
    pages = [json.loads(line) for line in file]

for page in pages:

    lines = [
        line.strip()
        for line in page["text"].splitlines()
        if line.strip()
    ]

    counts = Counter(lines)
    duplicates = {
        line: count
        for line, count in counts.items()
        if count > 1
    }

    if duplicates:
        print("\nTextbook:", page["source"])
        print("PDF Page:", page["page"])
        print("Duplicate lines:", duplicates)
