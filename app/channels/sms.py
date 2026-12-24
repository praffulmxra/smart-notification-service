from app.channels.base import BaseChannel

class SmsChannel(BaseChannel):
    def send(self, recipient:str, message:str)->bool:
        print(f"[SMS] sending to {recipient}: {message}")
        
        if "[fail-sms]" in message:
            print(f"[SMS] FAILED sending to {recipient}: {message}")
            return False
        
        return True