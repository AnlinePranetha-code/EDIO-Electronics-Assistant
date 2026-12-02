
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "raw_pages.jsonl"

with open(DATA_FILE, "r", encoding="utf-8") as file:
    pages = [json.loads(line) for line in file]

print("Total extracted pages:", len(pages))

# Display a few pages from each textbook
for source in set(p["source"] for p in pages):

    print("\n" + "=" * 60)
    print("TEXTBOOK:", source)

    book_pages = [p for p in pages if p["source"] == source]

    for page in book_pages[:3]:
        print("\nPDF PAGE:", page["page"])
        print("TEXT PREVIEW:")
        print(page["text"][:1000])
        print("-" * 50)
