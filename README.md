# EDIOX – Electronics Book Assistant

An AI-powered, textbook-grounded electronics assistant that helps Diploma and B.E. students understand electronics concepts and solve numerical problems.

## 1. Project Overview

EDIOX is a Retrieval-Augmented Generation (RAG) based chatbot that answers electronics-related questions using two textbooks by James M. Fiore:

- DC Electrical Circuit Analysis
- Semiconductor Devices

It retrieves relevant textbook content, generates context-based answers using Google Gemini, and provides textbook names and PDF page references.

EDIOX also supports numerical problem-solving using SymPy.

## 2. Key Features

- **Theory Question Answering:** Provides explanations based on the supplied electronics textbooks.
- **Hybrid Retrieval:** Combines semantic vector search and BM25 keyword search.
- **Reciprocal Rank Fusion:** Combines results from different retrieval methods.
- **Cross-Encoder Reranking:** Reranks the top 15 candidates and selects the best 5.
- **Numerical Problem Solving:** Uses SymPy for supported calculations.
- **Textbook References:** Provides source textbook names and PDF page numbers.
- **Knowledge Boundary Handling:** Indicates when an answer cannot be found in the available textbook content.
- **Interactive Chat Interface:** Built using Streamlit.

## 3. Technology Stack

| Component             | Technology             |
| --------------------- | ---------------------- |
| Programming Language  | Python                 |
| PDF Extraction        | PyMuPDF                |
| Embedding Model       | BAAI/bge-small-en-v1.5 |
| Vector Database       | ChromaDB               |
| Keyword Retrieval     | BM25                   |
| Hybrid Retrieval      | Reciprocal Rank Fusion |
| Reranking             | Cross-Encoder          |
| Answer Generation     | Google Gemini API (gemini-3.5-flash-lite)    |
| Numerical Computation | SymPy                  |
| User Interface        | Streamlit              |

## 4. System Architecture

![EDIOX System Architecture](./assets/architecture.png)

## 5. RAG Workflow

### Step 1 – Document Processing

- Extract text from the two PDF textbooks using PyMuPDF.
- Clean unnecessary whitespace and irrelevant content.
- Divide the extracted text into smaller overlapping chunks.

### Step 2 – Embedding Generation

- Generate embeddings using BAAI/bge-small-en-v1.5.
- Store the embeddings in ChromaDB.

### Step 3 – Hybrid Retrieval

- Perform semantic vector search.
- Perform keyword-based BM25 search.
- Combine both result sets using Reciprocal Rank Fusion (RRF).

### Step 4 – Reranking

- Retrieve the top 15 hybrid candidates.
- Apply a Cross-Encoder reranker.
- Select the best 5 chunks.

### Step 5 – Answer Generation

- Pass the retrieved textbook context to Google Gemini.
- Generate an answer grounded in the retrieved content.
- Include textbook names and PDF page references.

### Step 6 – Numerical Problem Solving

- Detect supported numerical questions.
- Extract numerical values and units.
- Use SymPy to calculate the unknown quantity.
- Display the formula, substitutions, and result.

## 6. Source Code – `src/`

The `src/` directory contains the core document-processing, retrieval, evaluation, and numerical-solving modules.

| File                      | Purpose                                                                                             |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| `pdf_loader.py`           | Extracts text and page information from PDF textbooks.                                              |
| `check_extraction.py`     | Checks the extracted PDF content.                                                                   |
| `clean_pages.py`          | Cleans extracted text.                                                                              |
| `chunk_pages.py`          | Splits cleaned pages into overlapping text chunks.                                                  |
| `filter_chunks.py`        | Removes irrelevant and low-quality chunks.                                                          |
| `embed_store.py`          | Generates embeddings and stores them in ChromaDB.                                                   |
| `bm25_search.py`          | Implements BM25 keyword-based retrieval.                                                            |
| `hybrid_search.py`        | Combines vector search, BM25, reranking, Gemini answer generation, and numerical question handling. |
| `numerical_solver.py`     | Solves supported numerical problems using SymPy.                                                    |
| `evaluate_retrieval.py`   | Evaluates retrieval performance using expected supporting pages.                                    |
| `find_gold_pages.py`      | Helps identify expected supporting textbook pages for evaluation.                                   |
| `inspect_duplicates.py`   | Inspects duplicate chunks.                                                                          |
| `inspect_retrieved.py`    | Inspects retrieved search results.                                                                  |
| `inspect_short_chunks.py` | Inspects short text chunks.                                                                         |
| `test_search.py`          | Tests vector retrieval results.                                                                     |

## 7. Dataset and Processing Statistics

The project uses two electronics textbooks by James M. Fiore.

| Metric                    |            Result |
| ------------------------- | ----------------: |
| Total PDF pages extracted |               859 |
| Final processed chunks    |             1,590 |
| Embedding model           | BGE Small EN v1.5 |
| Vector database           |          ChromaDB |

The original textbook PDFs and generated vector database are not included in this repository.

## 8. Retrieval Evaluation

The retrieval system was evaluated using 10 electronics-related questions.

The evaluation checks whether the expected textbook and supporting PDF page appear within the top 5 retrieved results.

| Retrieval Method             | Top-5 Hits | Hit Rate |
| ---------------------------- | ---------: | -------: |
| Vector-Only Retrieval        |       6/10 |      60% |
| Hybrid Retrieval + Reranking |       6/10 |      60% |

### Evaluation Observation

Hybrid retrieval and reranking changed the retrieved results, helping some questions while missing others.

The overall Top-5 hit rate remained 60% in this preliminary evaluation. Further retrieval tuning and testing with a larger question set are required.

## 9. Project Structure

```text
EDIO_Electronics_Assistant/
│
├── assets/
│   └── ediox_icon.png
│
├── books/
│   └── Textbook PDFs (not included)
│
├── src/
│   ├── pdf_loader.py
│   ├── check_extraction.py
│   ├── clean_pages.py
│   ├── chunk_pages.py
│   ├── filter_chunks.py
│   ├── embed_store.py
│   ├── bm25_search.py
│   ├── hybrid_search.py
│   ├── numerical_solver.py
│   ├── evaluate_retrieval.py
│   ├── find_gold_pages.py
│   ├── inspect_duplicates.py
│   ├── inspect_retrieved.py
│   ├── inspect_short_chunks.py
│   └── test_search.py
│
├── evaluation/
│   └── questions.json
│
├── app.py
├── requirements.txt
├── README.md
├── DEVELOPMENT_LOG.md
└── .gitignore
```

## 10. Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git
- Google Gemini API key

### Step 1 – Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd EDIO-Electronics-Assistant
```

### Step 2 – Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3 – Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 – Configure the Gemini API Key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never upload your API key to GitHub.

### Step 5 – Add the Textbooks

Place the required textbook PDFs inside the `books/` directory.

### Step 6 – Prepare the Data

Run the document-processing scripts in the following order:

```bash
python src/pdf_loader.py
python src/clean_pages.py
python src/chunk_pages.py
python src/filter_chunks.py
python src/embed_store.py
```

This generates the processed data and vector database required by the application.

### Step 7 – Run EDIOX

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal.

## 11. Demo Video

**EDIOX – Electronics Book Assistant Demonstration**

[Watch the EDIOX Demo Video](https://youtu.be/LHyEKKw7tTg)

The demonstration covers:

- Theory question answering.
- Numerical problem-solving.
- Textbook references.
- Handling questions outside the available textbook knowledge.

## 12. Conclusion

EDIOX demonstrates how Retrieval-Augmented Generation, hybrid information retrieval, Cross-Encoder reranking, and symbolic computation can be combined to create a textbook-grounded electronics learning assistant.

The goal is to make electronics learning more accessible through context-based explanations, numerical solutions, and references to original learning materials.

---

**Project:** EDIOX – Electronics Book Assistant
**Domain:** Artificial Intelligence | RAG | Electronics Education
**Interface:** Streamlit
