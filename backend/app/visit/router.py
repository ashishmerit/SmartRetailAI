from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.dependencies import require_admin
from app.database.database import get_db
from app.visit.model import Visit
from app.visit.schema import VisitResponse
from app.visit.service import start_visit_service

router = APIRouter(prefix="/visit", tags=["Customer Visit"])


@router.post("/start", response_model=VisitResponse)
async def start_visit(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_admin=Depends(require_admin),
):
    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")
    return start_visit_service(image, db)


@router.get("/", response_model=list[VisitResponse])
def get_all_visits(
    db: Session = Depends(get_db),
    current_admin=Depends(require_admin),
):
    return db.query(Visit).order_by(Visit.visit_time.desc()).all()
