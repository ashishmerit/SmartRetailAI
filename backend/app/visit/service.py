from pathlib import Path
import os
import tempfile

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.customer.service import get_customer_by_name
from app.ml.face_recognition import face_service
from app.visit.model import Visit


def start_visit_service(
    image: UploadFile,
    db: Session
):

    suffix = Path(image.filename or "").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        image_path = temp_file.name
        while chunk := image.file.read(1024 * 1024):
            temp_file.write(chunk)

    try:
        prediction = face_service.predict(image_path)
    finally:
        try:
            os.remove(image_path)
        except FileNotFoundError:
            pass

    customer = get_customer_by_name(
        db,
        prediction["customer"]
    )

    if customer is None:
        return {
            "customer_id": 0,
            "customer": prediction["customer"],
            "email": "",
            "phone": "",
            "confidence": prediction["confidence"],
            "visit_time": None,
            "location": "Unknown"
        }

    visit = Visit(

        customer_id=customer.id,

        confidence=prediction["confidence"],

        location="Store Entrance"

    )

    db.add(visit)

    db.commit()

    db.refresh(visit)

    return {

        "id": visit.id,

        "customer_id": customer.id,

        "customer": customer.name,

        "email": customer.email,

        "phone": customer.phone,

        "confidence": prediction["confidence"],

        "visit_time": visit.visit_time,

        "location": visit.location

    }
