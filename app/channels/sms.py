from app.channels.base import BaseChannel

class SmsChannel(BaseChannel):
    def send(self, recipient:str, message:str)->bool:
        print(f"[SMS] sending to {recipient}: {message}")
        return True