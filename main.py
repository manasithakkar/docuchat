from fastapi import FastAPI

app = FastAPI(title="DocuChat API")


@app.get("/")
def home():
    return {"message": "Welcome to DocuChat!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}