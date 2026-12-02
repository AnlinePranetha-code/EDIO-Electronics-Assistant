
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "chunks.jsonl"
OUTPUT_FILE = BASE_DIR / "data" / "final_chunks.jsonl"


def should_exclude(chunk):
    text = chunk["text"].strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Page number only
    if re.fullmatch(r"\d+", text):
        return True

    # Notes-only pages
    if all(line in {"Notes", "♫♫"} for line in lines):
        return True

    # Intentionally blank pages
    if "This page intentionally left not blank." in text:
        return True

    # Cover pages
    if (
        "James M. Fiore" in text
        and ("A Practical Approach" in text
             or "Theory and Application" in text)
        and len(text) < 250
    ):
        return True

    # Dedication page
    if text.startswith("For Karen"):
        return True

    return False


def main():
    kept = []
    removed = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)

            if should_exclude(chunk):
                removed.append(chunk)
            else:
                kept.append(chunk)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for chunk in kept:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print("Filtering completed!")
    print("Original chunks:", len(kept) + len(removed))
    print("Kept chunks:", len(kept))
    print("Removed chunks:", len(removed))
    print("Output:", OUTPUT_FILE)

    print("\nRemoved chunk details:")
    for chunk in removed:
        print(
            chunk["chunk_id"],
            chunk["source"],
            "Page:", chunk["page"]
        )


if __name__ == "__main__":
    main()
