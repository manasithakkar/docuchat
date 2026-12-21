from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, UploadFile, File, HTTPException
import pymupdf

app = FastAPI(title="DocuChat API")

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
            extracted_text += page.get_text() + "\n"

        document.close()

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this PDF."
            )

        return {
            "filename": file.filename,
            "total_pages": page_number + 1,
            "extracted_text": extracted_text
        }

    except Exception as error:
        if isinstance(error, HTTPException):
            raise error

        raise HTTPException(
            status_code=400,
            detail="Could not process this PDF."
        )