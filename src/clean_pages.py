
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "raw_pages.jsonl"
OUTPUT_FILE = BASE_DIR / "data" / "clean_pages.jsonl"


def clean_text(text):
    # Remove unnecessary spaces at line beginnings/endings
    lines = [line.strip() for line in text.splitlines()]

    # Remove consecutive empty lines
    cleaned_lines = []
    previous_empty = False

    for line in lines:
        if not line:
            if not previous_empty:
                cleaned_lines.append("")
            previous_empty = True
        else:
            cleaned_lines.append(line)
            previous_empty = False

    return "\n".join(cleaned_lines).strip()


def main():

    cleaned_pages = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:

        for line in file:
            page = json.loads(line)

            cleaned_page = {
                "source": page["source"],
                "page": page["page"],
                "text": clean_text(page["text"])
            }

            cleaned_pages.append(cleaned_page)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        for page in cleaned_pages:
            file.write(
                json.dumps(page, ensure_ascii=False) + "\n"
            )

    print("Text cleaning completed!")
    print("Total pages:", len(cleaned_pages))
    print("Output:", OUTPUT_FILE)

    empty_pages = sum(
        1 for page in cleaned_pages if not page["text"]
    )

    print("Empty pages:", empty_pages)


if __name__ == "__main__":
    main()
