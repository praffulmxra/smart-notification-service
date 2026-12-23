from pydantic import BaseModel,Field
from typing import Literal

class NotificationRequest(BaseModel):
    recipient:str = Field(min_length = 1)
    message:str  = Field(min_length = 1)
    type: Literal["otp","order","promo","alert"]
    idempotency_key:str = Field(min_length=1)

class NotificationResponse(BaseModel):
    notification_id:str
    status:str

class StatusResponse(BaseModel):
    notification_id:str
    status:str
    channel:str | None = None    