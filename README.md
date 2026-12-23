# DocuChat – Chat with Your Documents

DocuChat is a document question-answering application that lets users upload PDF files and ask questions about their contents. It combines semantic search, keyword retrieval, and a locally running language model to generate context-aware answers with source references.

## Features

- **PDF Upload:** Upload and store multiple PDF documents.
- **Persistent Storage:** Uploaded documents remain available after restarting the backend.
- **Hybrid Search:** Combines semantic search using FAISS with keyword retrieval using BM25.
- **Retrieval-Augmented Generation (RAG):** Retrieves relevant document passages before generating answers.
- **Local AI:** Uses Ollama with Llama 3.2, without requiring a paid AI API.
- **Source Citations:** Displays relevant source passages, filenames, page numbers, and similarity scores.
- **Conversation History:** Supports follow-up questions using recent conversation context.
- **Document Management:** View and delete uploaded documents.

## Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| PDF Processing | PyMuPDF |
| Semantic Search | Sentence Transformers, FAISS |
| Keyword Search | BM25 |
| Language Model | Ollama, Llama 3.2 |
| Testing | Pytest, HTTPX |

## How It Works

1. The user uploads a PDF.
2. PyMuPDF extracts text and page information.
3. Extracted text is divided into overlapping chunks.
4. Sentence Transformers generates embeddings for semantic search.
5. FAISS and BM25 retrieve relevant passages using hybrid ranking.
6. Retrieved passages are passed to the local Llama model through Ollama.
7. The generated answer is displayed with source references.

## Architecture

```text
Frontend (HTML, CSS, JavaScript)
              |
              v
         FastAPI Backend
              |
       PDF Processing
              |
       Text Chunking
              |
       Hybrid Retrieval
        /           \
      FAISS         BM25
        \           /
         Relevant Context
              |
        Ollama (Llama 3.2)
              |
        Generated Answer
              |
       Answer + Sources
```

## Getting Started

### Prerequisites

- Python 3.12+
- [Ollama](https://ollama.com/)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/manasithakkar/docuchat.git
cd docuchat
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install fastapi uvicorn python-multipart pymupdf sentence-transformers faiss-cpu rank-bm25 numpy requests pytest httpx
```

### 4. Set up Ollama

Install Ollama, then download the model:

```bash
ollama pull llama3.2:3b
```

Make sure Ollama is running before asking questions.

### 5. Start the backend

```bash
python -m uvicorn main:app --reload
```

The API runs at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 6. Start the frontend

Open `frontend/index.html` using VS Code Live Server.

The frontend runs at:

`http://127.0.0.1:5500/frontend/`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API welcome message |
| GET | `/health` | Health check |
| GET | `/documents` | List uploaded documents |
| POST | `/upload` | Upload and index a PDF |
| POST | `/ask` | Ask a question about a document |
| DELETE | `/documents/{document_id}` | Delete a document |

## Running Tests

Run the automated test suite:

```bash
pytest -v
```

The test suite covers API health checks, PDF uploads, invalid files, document listing and deletion, and question-answering endpoints.

## Project Structure

```text
docuchat/
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── services/
│   ├── answer_generator.py
│   ├── document_processor.py
│   └── document_store.py
├── tests/
│   └── test_main.py
├── uploads/              # Locally stored PDFs (not committed)
├── main.py
├── test_search.py
└── README.md
```

## Future Improvements

- Support additional document formats.
- Improve retrieval relevance and ranking.
- Add document-level conversation management.
- Expand automated test coverage.

---

**Built by Manasi Thakkar**

[GitHub](https://github.com/manasithakkar)
