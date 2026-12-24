from app.channels.base import BaseChannel

class PushChannel(BaseChannel):
    def send(self, recipient:str, message:str)->bool:
        print(f"[PUSH] sending to {recipient}: {message}")

        if "[fail-push]" in message:
            print(f"[PUSH] FAILED sending to {recipient}: {message}")
            return False
        
        return True