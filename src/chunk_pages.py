
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "clean_pages.jsonl"
OUTPUT_FILE = BASE_DIR / "data" / "chunks.jsonl"

CHUNK_SIZE = 1200
OVERLAP = 200


def split_text(text):
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))

        # Prefer ending at a line break instead of cutting mid-line
        if end < len(text):
            boundary = text.rfind("\n", start + 800, end)
            if boundary != -1:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(end - OVERLAP, start + 1)

    return chunks


def main():
    all_chunks = []
    chunk_id = 0

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            page = json.loads(line)

            page_chunks = split_text(page["text"])

            for chunk in page_chunks:
                all_chunks.append({
                    "chunk_id": chunk_id,
                    "source": page["source"],
                    "page": page["page"],
                    "text": chunk
                })
                chunk_id += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for chunk in all_chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print("Chunking completed!")
    print("Total chunks:", len(all_chunks))
    print("Output:", OUTPUT_FILE)

    if all_chunks:
        print("\nFirst chunk preview:")
        print("Source:", all_chunks[0]["source"])
        print("Page:", all_chunks[0]["page"])
        print("Text:", all_chunks[0]["text"][:500])


if __name__ == "__main__":
    main()
