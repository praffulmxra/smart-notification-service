from fastapi import Depends,FastAPI,HTTPException,status
from uuid import uuid4
from app.schemas import NotificationRequest,NotificationResponse,StatusResponse
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.models import Notification
from sqlalchemy.exc import IntegrityError
from app.queue import notification_queue
from app.worker import process_notification

app = FastAPI(
    title = "Smart Notification Service"
)
Base.metadata.create_all(bind=engine)

@app.get("/")
def home():
    return{"message":"welcome"}


@app.post("/send",response_model=NotificationResponse,status_code=status.HTTP_202_ACCEPTED)
def sendresponse(
    payload: NotificationRequest,
    db: Session = Depends(get_db)
):
    existing = (
        db.query(Notification)
        .filter(Notification.idempotency_key == payload.idempotency_key)
        .first()
    )
    if existing:
        return{
            "notification_id": existing.id,
            "status": existing.status
        }
    
    notification_id = str(uuid4())
    new_notification = Notification(
    id=notification_id,
    recipient=payload.recipient,
    message=payload.message,
    type=payload.type,
    idempotency_key=payload.idempotency_key,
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
            return{
                "notification_id": existing.id,
                "status": existing.status
            }
        raise

    db.refresh(new_notification)
    notification_queue.enqueue(process_notification, new_notification.id)
    return {"notification_id":new_notification.id,
            "status":new_notification.status,}




@app.get("/status/{notification_id}",response_model=StatusResponse)
def getresponse(
    notification_id:str,
    db: Session = Depends(get_db)
):
    record = db.query(Notification).filter(Notification.id == notification_id).first()      
    if record is None:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )
    return{
        "notification_id":record.id,
        "status": record.status,
        "channel": record.channel
    }