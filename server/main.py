from contextlib import asynccontextmanager
from io import BytesIO
from threading import Lock

from fastapi import FastAPI, UploadFile, File, HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from server.models.fashion_model import FashionModel


inference_lock = Lock()

MAX_UPLOAD_SIZE = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000


@asynccontextmanager
async def lifespan(app: FastAPI):

    app.state.fashion_model = FashionModel()

    yield

    app.state.fashion_model = None


app = FastAPI(
    title="AI Wardrobe API",
    description="Multimodal AI-powered wardrobe management",
    version="0.2.0",
    lifespan=lifespan
)


@app.get("/")
def root():

    return {
        "message": "Welcome to AI Wardrobe API",
        "version": "0.2.0"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "version": "0.2.0",
        "models": {
            "fashion": "loaded"
        }
    }


@app.post("/predict/garment")
def predict_garment(file: UploadFile = File(...)):

    contents = file.file.read(MAX_UPLOAD_SIZE + 1)

    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 10 MB"
        )

    try:

        with Image.open(BytesIO(contents)) as uploaded:

            if uploaded.width * uploaded.height > MAX_IMAGE_PIXELS:
                raise HTTPException(
                    status_code=413,
                    detail="Image resolution is too large"
                )

            image = ImageOps.exif_transpose(uploaded).convert("RGB")

    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):

        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    with inference_lock:

        result = app.state.fashion_model.predict(image)

    return result


@app.post("/predict/label")
def predict_label(file: UploadFile = File(...)):

    contents = file.file.read(MAX_UPLOAD_SIZE + 1)

    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 10 MB"
        )

    try:
        with Image.open(BytesIO(contents)) as uploaded:

            if uploaded.width * uploaded.height > MAX_IMAGE_PIXELS:
                raise HTTPException(
                    status_code=413,
                    detail="Image resolution is too large"
                )

            image = ImageOps.exif_transpose(uploaded).convert("RGB")

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    with inference_lock:

        if getattr(app.state, "ocr_model", None) is None:

            from server.models.ocr_model import OCRModel

            app.state.ocr_model = OCRModel()

        result = app.state.ocr_model.predict(image)

    return result
