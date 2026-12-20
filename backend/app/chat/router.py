from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_customer
from app.auth.model import User
from app.chat.model import Chat
from app.chat.schema import ChatCreate, ChatResponse, CustomerChatCreate
from app.chat.service import create_chat
from app.database.database import get_db

router = APIRouter(prefix="/chat", tags=["Chat"])


def get_customer_id(current_user: User) -> int:
    if current_user.customer_id is None:
        raise HTTPException(
            status_code=403,
            detail="Customer profile is not linked to this account.",
        )
    return current_user.customer_id


@router.get("/me", response_model=list[ChatResponse])
def get_my_chats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_customer),
):
    customer_id = get_customer_id(current_user)
    return (
        db.query(Chat)
        .filter(Chat.customer_id == customer_id)
        .order_by(Chat.timestamp.asc())
        .all()
    )


@router.post("/me", response_model=ChatResponse)
def send_my_message(
    payload: CustomerChatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_customer),
):
    customer_id = get_customer_id(current_user)
    service_payload = ChatCreate(
        customer_id=customer_id,
        user_message=payload.user_message.strip(),
    )
    return create_chat(db, service_payload)
