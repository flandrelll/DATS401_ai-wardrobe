from fastapi import FastAPI

app = FastAPI(
    title="AI Wardrobe API",
    description="Multimodal AI-powered wardrobe management",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to AI Wardrobe API",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "version": "0.1.0"
    }
