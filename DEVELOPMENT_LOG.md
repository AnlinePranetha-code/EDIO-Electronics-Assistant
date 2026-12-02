# Development Log – EDIO Electronics Book Assistant

## Step 1 – Project Setup and Environment Configuration

### 1. Objective

The objective of this step was to prepare the development environment and install the required Python libraries for building the Electronics Book Assistant.

### 2. Project Setup

- Created the project folder named `EDIO_Electronics_Assistant`.
- Extracted the provided challenge ZIP file.
- Identified and organized the two reference textbooks:
  - Fiore – DC Electrical Circuit Analysis
  - Fiore – Semiconductor Devices
- Opened the project in Visual Studio Code.
- Created a Python virtual environment to manage project dependencies separately.

### 3. Environment Configuration

**Programming Language:** Python

**Code Editor:** Visual Studio Code

**Virtual Environment:** Python `venv`

Commands used:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

### 4. Library Installation

Installed the following Python libraries:

```powershell
pip install pymupdf sentence-transformers chromadb rank-bm25 sympy streamlit python-dotenv
```

| Library | Purpose |
|---|---|
| PyMuPDF | Extract text and page information from PDF textbooks |
| Sentence Transformers | Convert text into numerical embeddings |
| ChromaDB | Store and retrieve vector embeddings |
| Rank-BM25 | Perform keyword-based document retrieval |
| SymPy | Perform symbolic mathematical calculations |
| Streamlit | Build the chatbot user interface |
| python-dotenv | Manage environment variables and API configurations |

### 5. Installation Verification

Executed the following command to verify the installation:

```powershell
python -c "import fitz, chromadb, sympy, streamlit; print('Everything installed successfully!')"
```

**Result:** All tested libraries were imported successfully.

### 6. Outcome

- Python development environment configured successfully.
- Virtual environment created and activated.
- Required libraries installed.
- Project is ready for the PDF extraction and data preparation stage.

### 7. Next Step

Extract text from both electronics textbooks using PyMuPDF while preserving the original PDF page numbers and source information.

## Step 2 – PDF Extraction

### Objective
Extract content from the two provided electronics textbooks while preserving PDF page numbers and document information.

### Implementation
- Used PyMuPDF (`fitz`) for PDF text extraction.
- Processed each textbook page by page.
- Preserved the source filename and original PDF page number.
- Saved extracted records in JSONL format.
- Created a verification script to inspect extracted text.

### Output
- `data/raw_pages.jsonl`

### Validation
- Checked total extracted pages.
- Identified pages with missing extracted text.
- Inspected sample text from both textbooks.

### Outcome
Pending execution and verification.

### Next Step
Clean the extracted content, identify sections and prepare metadata-aware text chunks for retrieval.

### Text Cleaning

- Created `src/clean_pages.py` to clean the extracted textbook text.
- Removed unnecessary leading/trailing whitespace and consecutive blank lines.
- Preserved repeated headings, equations, symbols, and other meaningful content.
- Saved the cleaned pages in `data/clean_pages.jsonl`.
- Successfully processed 859 pages with 0 empty pages.

**Outcome:** Text extraction and basic cleaning are completed. The cleaned textbook content is ready for chunking.

### Chunk Filtering

- Inspected chunks containing fewer than 200 characters.
- Identified cover pages, page-number-only pages, notes pages, blank pages, and dedication content.
- Created `src/filter_chunks.py` to remove clearly irrelevant chunks.
- Preserved useful questions, headings, and technical content.
- Original chunks: 1,598.
- Removed chunks: 8.
- Remaining chunks: 1,590.
- Saved the filtered dataset as `data/final_chunks.jsonl`.

**Outcome:** Initial extraction, cleaning, chunking, and filtering are completed.

### Final Chunk Verification

- Verified the filtered dataset in `data/final_chunks.jsonl`.
- Confirmed 1,590 chunks are available.
- Confirmed all chunk IDs are unique.
- Confirmed both textbooks are included.
- Inspected the first chunk to verify that actual book content is retained.

**Outcome:** Text extraction, cleaning, chunking, and filtering are completed successfully.

## Step 4 – Embeddings and Vector Database

### Objective
Convert the final textbook chunks into numerical embeddings and store them in ChromaDB.

### Implementation
- Selected BAAI/bge-small-en-v1.5 as the embedding model.
- Used Sentence Transformers to generate embeddings.
- Configured embedding batch size as 64.
- Used cosine similarity as the ChromaDB distance metric.
- Stored embeddings, original text, and metadata.
- Created a persistent ChromaDB database.

### Results
- Total input chunks: 1,590
- Embedding dimensions: 384
- Total vectors stored: 1,590
- Database: data/chroma_db

**Outcome:** Successfully generated and stored embeddings for all 1,590 textbook chunks.

## Step 5 – Vector Search Baseline

### Objective
Test whether the ChromaDB vector database can retrieve relevant textbook content using semantic similarity.

### Implementation
- Created `src/test_search.py`.
- Loaded the BGE embedding model.
- Converted the user's question into an embedding.
- Queried ChromaDB using cosine distance.
- Retrieved the top 5 matching textbook chunks.
- Displayed source, PDF page number, chunk ID, distance, and content.

### Test Query
What is Ohm's law?

### Results
- Top 5 results were retrieved successfully.
- Exact explanation of Ohm's law was found on PDF page 79.
- The expected supporting page appeared at rank 4.
- Top-5 hit: Yes.

**Outcome:** Vector-only semantic retrieval is working. This result will serve as our baseline for comparison with improved retrieval.