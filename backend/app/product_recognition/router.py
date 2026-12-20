from pathlib import Path
import os
import tempfile

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException

from app.product_recognition.product_recognition import product_service
from app.product_recognition.schema import ProductPrediction
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/products", tags=["Product Recognition"])


@router.post(
    "/predict",
    response_model=list[ProductPrediction]
)
async def predict_product(
    image: UploadFile = File(...),
    current_user=Depends(get_current_user),
):
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")

    suffix = Path(image.filename or "").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        image_path = temp_file.name
        while chunk := image.file.read(1024 * 1024):
            temp_file.write(chunk)

    try:
        return product_service.predict(image_path)
    finally:
        try:
            os.remove(image_path)
        except FileNotFoundError:
            pass
