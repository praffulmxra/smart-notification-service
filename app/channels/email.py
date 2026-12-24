from app.channels.base import BaseChannel

class EmailChannel(BaseChannel):
    def send(self, recipient:str, message:str)->bool:
        print(f"[EMAIL] sending to {recipient}: {message}")

        if "[fail-email]" in message:
            print(f"[EMAIL] FAILED sending to {recipient}: {message}")
            return False
        
        return True