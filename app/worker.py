from rq import SimpleWorker
from app.channels import CHANNELS
from app.database import SessionLocal
from app.models import Notification
from app.queue import notification_queue, redis_conn
import time
from app.router import get_channel_order

FALLBACK_CHAIN = ["email", "sms", "push"]
MAX_RETRIES_PER_CHANNEL = 2
BASE_DELAY = 2

def process_notification(notification_id: str):
    db = SessionLocal()

    try:
        notification = db.query(Notification).filter(Notification.id == notification_id).first()

        if not notification:
            print(f"Notification {notification_id} not found")
            return 

        category, channel_order = get_channel_order(notification.message)
        print(f"[ML ROUTER] predicted='{category}' -> order={channel_order}")

        for channel_name in channel_order:
            for attempt in range(MAX_RETRIES_PER_CHANNEL):
                notification.attempts+=1

                success = CHANNELS[channel_name].send(notification.recipient,notification.message)

                if success:
                    notification.channel = channel_name
                    notification.status = "sent"
                    db.commit()

                    print(f"Delivered via {channel_name} on attempt {notification.attempts}")
                    return

                else:
                    if attempt < MAX_RETRIES_PER_CHANNEL-1:
                        delay = BASE_DELAY * (2**attempt)
                        print(f"[{channel_name.upper()}] retrying in {delay}s...")
                        time.sleep(delay)

            print(f"[{channel_name.upper()}] exhausted retries, trying fallback...")

        notification.status = "failed"
        notification.channel = None
        db.commit()
        print(f"All channels failed for notification {notification.id}")

    finally:
        db.close()    


if __name__ =="__main__":
    worker = SimpleWorker([notification_queue],connection=redis_conn)
    print("Worker listening on 'notifications' queue...")
    worker.work()