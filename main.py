from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, UploadFile, File, HTTPException
import pymupdf
import uuid
from services.document_store import add_document
from pydantic import BaseModel
from services.document_store import search_document_store
from services.answer_generator import generate_answer
from pathlib import Path

app = FastAPI(title="DocuChat API")

@app.on_event("startup")
def load_saved_documents():
    upload_folder = Path("uploads")

    if not upload_folder.exists():
        return

    for file_path in upload_folder.glob("*.pdf"):
        document_id = file_path.stem

        pdf = pymupdf.open(file_path)
        extracted_text = ""

        for page in pdf:
            for block in page.get_text("blocks"):
                block_text = block[4].strip()

                if block_text:
                    extracted_text += block_text + "\n\n"

        pdf.close()

        if extracted_text.strip():
            add_document(
                document_id,
                file_path.name,
                extracted_text
            )

    print(f"Loaded {len(list(upload_folder.glob('*.pdf')))} saved PDF(s).")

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

    for file_path in upload_folder.glob("*.pdf"):
        documents.append({
            "document_id": file_path.stem,
            "filename": file_path.name
        })

    return {"documents": documents}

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

        for page_number, page in enumerate(document):
            blocks = page.get_text("blocks")

            for block in blocks:
                block_text = block[4].strip()

                if block_text:
                    extracted_text += block_text + "\n\n"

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

        # Create chunks and a searchable FAISS index
        add_document(
            document_id,
            file.filename,
            extracted_text
        )

        return {
            "document_id": document_id,
            "filename": file.filename,
            "total_pages": page_number + 1,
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

    context = "\n\n".join(
        result["text"] for result in results
    )

    answer = generate_answer(
        request.question,
        context
    )

    return {
        "question": request.question,
        "answer": answer,
        "sources": results
    }