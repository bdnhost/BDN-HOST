from app import app
from models import Message
with app.app_context():
    messages = Message.query.order_by(Message.created_at.desc()).limit(5).all()
    print(f"נמצאו {len(messages)} הודעות אחרונות:")
    for m in messages:
        print(f"{m.id}: מ-{m.from_number} אל-{m.to_number} ({m.created_at}): {m.content[:50]}...")
