from fastapi import FastAPI,HTTPException,status
from uuid import uuid4
from app.schemas import NotificationRequest,NotificationResponse,StatusResponse

app = FastAPI(
    title = "Smart Notification Service"
)
notifications_db: dict[str,dict]={}

@app.get("/")
def home():
    return{"message":"welcome"}


@app.post("/send",response_model=NotificationResponse,status_code=status.HTTP_202_ACCEPTED)
def sendresponse(
    payload: NotificationRequest
):
    notification_id = str(uuid4())
    notifications_db[notification_id] = {
        "notification_id":notification_id,
        "status" : "queued",
        "channel" : None,
        "recipient" : payload.recipient,
        "message" : payload.message,
        "type" : payload.type,
        "idempotency_key" : payload.idempotency_key
    }

    return {"notification_id":notification_id,"status":"queued"}




@app.get("/status/{notification_id}",response_model=StatusResponse)
def getresponse(
    notification_id:str
):
    record = notifications_db.get(notification_id)      
    if record is None:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )
    return record