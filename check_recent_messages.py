from app import app
from models import Message
with app.app_context():
    messages = Message.query.order_by(Message.id.desc()).limit(5).all()
    print(f"נמצאו {len(messages)} הודעות אחרונות:")
    for m in messages:
        print(f"ID: {m.id}, תוכן: {m.content[:50]}...")
        print(f"  - סטטוס: {m.status}, כיוון: {m.direction}")
        print(f"  - thread_id: {m.thread_id}, שולח: {m.sender_id}")
        print("------------------------------------------")
