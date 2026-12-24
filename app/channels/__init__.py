from app.channels.base import BaseChannel
from app.channels.email import EmailChannel
from app.channels.push import PushChannel
from app.channels.sms import SmsChannel

CHANNELS: dict[str, BaseChannel]={
    "email": EmailChannel(),
    "push": PushChannel(),
    "sms": SmsChannel()
}