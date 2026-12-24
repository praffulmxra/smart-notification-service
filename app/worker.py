from rq import SimpleWorker
from app.channels import CHANNELS
from app.database import SessionLocal
from app.models import Notification
from app.queue import notification_queue, redis_conn

def process_notification(notification_id: str):
    db = SessionLocal()

    try:
        notification = db.query(Notification).filter(Notification.id == notification_id).first()

        if not notification:
            print(f"Notification {notification_id} not found")
            return 

        channel_name = "email"
        notification.attempts +=1

        success = CHANNELS[channel_name].send(notification.recipient,notification.message)

        notification.channel = channel_name
        notification.status = "sent" if success else "failed"

        db.commit()

    finally:
        db.close()    


if __name__ =="__main__":
    worker = SimpleWorker([notification_queue],connection=redis_conn)
    print("Worker listening on 'notifications' queue...")
    worker.work()