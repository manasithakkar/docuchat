from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, UploadFile, File, HTTPException
import pymupdf
import uuid
from services.document_store import (
    add_document,
    delete_document,
    get_document_filename
)
from pydantic import BaseModel, Field
from services.document_store import search_document_store
from services.answer_generator import generate_answer
from pathlib import Path


app = FastAPI(title="DocuChat API")

@app.on_event("startup")
def load_saved_documents():
    upload_folder = Path("uploads")

    if not upload_folder.exists():
        return

    pdf_files = list(upload_folder.glob("*.pdf"))

    for file_path in pdf_files:
        document_id = file_path.stem

        pdf = pymupdf.open(file_path)
        page_texts = []

        for page_number, page in enumerate(pdf, start=1):
            page_text = ""

            for block in page.get_text("blocks"):
                block_text = block[4].strip()

                if block_text:
                    page_text += block_text + "\n\n"

            page_texts.append({
                "page": page_number,
                "text": page_text
            })

        pdf.close()

        if any(item["text"].strip() for item in page_texts):
            metadata_path = file_path.with_suffix(".txt")
            filename = (
                metadata_path.read_text(encoding="utf-8")
                if metadata_path.exists()
                else file_path.name
            )

            add_document(document_id, filename, page_texts)

    print(f"Loaded {len(pdf_files)} saved PDF(s).")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Welcome to DocuChat!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/documents")
def get_documents():
    upload_folder = Path("uploads")

    if not upload_folder.exists():
        return {"documents": []}

    documents = []

    pdf_files = sorted(
        upload_folder.glob("*.pdf"),
        key=lambda path: path.stat().st_mtime,
        reverse=True  # newest first
    )

    for file_path in pdf_files:
        metadata_path = file_path.with_suffix(".txt")

        filename = (
            metadata_path.read_text(encoding="utf-8")
            if metadata_path.exists()
            else file_path.name
        )

        documents.append({
            "document_id": file_path.stem,
            "filename": filename
        })

    return {"documents": documents}

@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
    upload_folder = Path("uploads")

    pdf_path = upload_folder / f"{document_id}.pdf"
    metadata_path = upload_folder / f"{document_id}.txt"

    if not pdf_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    pdf_path.unlink()

    if metadata_path.exists():
        metadata_path.unlink()

    delete_document(document_id)

    return {"message": "Document deleted successfully."}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = await file.read()

    try:
        document = pymupdf.open(stream=content, filetype="pdf")

        extracted_text = ""
        page_texts = []

        for page_number, page in enumerate(document, start=1):
            page_text = ""

            blocks = page.get_text("blocks")

            for block in blocks:
                block_text = block[4].strip()

                if block_text:
                    page_text += block_text + "\n\n"

            extracted_text += page_text
            page_texts.append({
                "page": page_number,
                "text": page_text
            })

        document.close()

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this PDF."
            )

        # Generate a unique ID for this document
        document_id = str(uuid.uuid4())

        upload_folder = Path("uploads")
        upload_folder.mkdir(exist_ok=True)

        file_path = upload_folder / f"{document_id}.pdf"
        file_path.write_bytes(content)

        metadata_path = upload_folder / f"{document_id}.txt"
        metadata_path.write_text(file.filename, encoding="utf-8")

        # Create chunks and a searchable FAISS index
        add_document(
            document_id,
            file.filename,
            page_texts
        )

        return {
            "document_id": document_id,
            "filename": file.filename,
            "total_pages": page_number,
            "message": "Document uploaded and indexed successfully."
        }

    except Exception as error:
        if isinstance(error, HTTPException):
            raise error

        raise HTTPException(
            status_code=400,
            detail="Could not process this PDF."
        )

class QuestionRequest(BaseModel):
    document_id: str
    question: str
    history: list[dict[str, str]] = Field(default_factory=list)

@app.post("/ask")
async def ask_question(request: QuestionRequest):
    results = search_document_store(
        request.document_id,
        request.question
    )

    if results is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found. Please upload it again."
        )

    if not results:
        return {"message": "No relevant information found."}

    filename = get_document_filename(request.document_id)

    for result in results:
        result["filename"] = filename

    context = "\n\n".join(
        f"Page {result['page']}:\n{result['text']}"
        for result in results
    )

    answer = generate_answer(
        request.question,
        context,
        request.history
    )

    return {
        "question": request.question,
        "answer": answer,
        "sources": results
    }