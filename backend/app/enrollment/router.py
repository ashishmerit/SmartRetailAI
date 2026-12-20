from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException

from sqlalchemy.orm import Session

from app.database.database import get_db

from app.enrollment.schema import EnrollmentResponse
from app.enrollment.service import enroll_customer

from app.enrollment.service import retrain_face_service
from app.auth.dependencies import require_admin


router = APIRouter(

    prefix="/enrollment",

    tags=["Customer Enrollment"]

)

@router.post("/retrain")
def retrain(current_admin=Depends(require_admin)):

    return retrain_face_service()

@router.post(

    "/customer",

    response_model=EnrollmentResponse

)

async def enroll(

    name: str = Form(...),

    email: str = Form(...),

    phone: str = Form(...),

    image: UploadFile = File(...),

    db: Session = Depends(get_db),
    current_admin=Depends(require_admin),

):
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")

    return await enroll_customer(

        name,

        email,

        phone,

        image,

        db,

    )
