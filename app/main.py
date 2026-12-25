from fastapi import Depends,FastAPI,HTTPException,status
from uuid import uuid4
from app.schemas import NotificationRequest,NotificationResponse,StatusResponse
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.models import Notification
from sqlalchemy.exc import IntegrityError
from app.queue import notification_queue
from app.worker import process_notification
import hashlib
import json

app = FastAPI(
    title = "Smart Notification Service"
)
# Base.metadata.create_all(bind=engine)


def compute_request_hash(payload: NotificationRequest) -> str:
    canonical = json.dumps(
        {
            "recipient": payload.recipient,
            "message": payload.message,
            "type": payload.type,
        },
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _handle_existing_notification(existing: Notification, req_hash: str) -> dict:
    if existing.request_hash != req_hash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key already used with a different request payload.",
        )
    return {
        "notification_id": existing.id,
        "status": existing.status,
    }


@app.get("/")
def home():
    return {"message": "welcome"}


@app.post("/send", response_model=NotificationResponse, status_code=status.HTTP_202_ACCEPTED)
def sendresponse(
    payload: NotificationRequest,
    db: Session = Depends(get_db),
):
    req_hash = compute_request_hash(payload)

    existing = (
        db.query(Notification)
        .filter(Notification.idempotency_key == payload.idempotency_key)
        .first()
    )
    if existing:
        return _handle_existing_notification(existing, req_hash)

    notification_id = str(uuid4())
    new_notification = Notification(
        id=notification_id,
        recipient=payload.recipient,
        message=payload.message,
        type=payload.type,
        idempotency_key=payload.idempotency_key,
        request_hash=req_hash,
        status="queued",
        channel=None,
    )

    db.add(new_notification)
    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        existing = (
            db.query(Notification)
            .filter(Notification.idempotency_key == payload.idempotency_key)
            .first()
        )
        if existing:
            return _handle_existing_notification(existing, req_hash)
        raise

    db.refresh(new_notification)

    try:
        notification_queue.enqueue(process_notification, new_notification.id)
    except Exception:
        new_notification.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Notification queue is currently unavailable. Please retry later.",
        )

    return {
        "notification_id": new_notification.id,
        "status": new_notification.status,
    }


@app.get("/status/{notification_id}", response_model=StatusResponse)
def getresponse(
    notification_id: str,
    db: Session = Depends(get_db),
):
    record = db.query(Notification).filter(Notification.id == notification_id).first()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )
    return {
        "notification_id": record.id,
        "status": record.status,
        "channel": record.channel,
    }