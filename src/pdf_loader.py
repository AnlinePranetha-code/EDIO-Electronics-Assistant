
import fitz
import json
from pathlib import Path

# Get the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

BOOKS_DIR = BASE_DIR / "books"
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

PDF_FILES = [
    "Fiore_DC_Electrical_Circuit_Analysis.pdf",
    "Fiore_Semiconductor_Devices.pdf"
]


def extract_pdf(pdf_path):

    document = fitz.open(pdf_path)
    extracted_pages = []

    for page_index, page in enumerate(document):

        text = page.get_text("text").strip()

        extracted_pages.append({
            "source": pdf_path.name,
            "page": page_index + 1,
            "text": text
        })

    document.close()

    return extracted_pages


def main():

    all_pages = []

    for filename in PDF_FILES:

        pdf_path = BOOKS_DIR / filename

        if not pdf_path.exists():
            print(f"File not found: {filename}")
            continue

        print(f"\nProcessing: {filename}")

        pages = extract_pdf(pdf_path)

        empty_pages = sum(
            1 for page in pages if not page["text"]
        )

        all_pages.extend(pages)

        print("Total pages:", len(pages))
        print("Pages with text:", len(pages) - empty_pages)
        print("Empty pages:", empty_pages)

    output_path = DATA_DIR / "raw_pages.jsonl"

    with open(output_path, "w", encoding="utf-8") as file:

        for page in all_pages:
            file.write(
                json.dumps(page, ensure_ascii=False) + "\n"
            )

    print("\nPDF extraction completed!")
    print("Total extracted pages:", len(all_pages))
    print("Saved to:", output_path)


if __name__ == "__main__":
    main()
