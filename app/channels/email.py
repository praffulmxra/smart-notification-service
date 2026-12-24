from app.channels.base import BaseChannel

class EmailChannel(BaseChannel):
    def send(self, recipient:str, message:str)->bool:
        print(f"[EMAIL] sending to {recipient}: {message}")
        return True