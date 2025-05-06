from app import app
from models import Message
with app.app_context():
    msg = Message.query.first()
    if msg:
        print("שדות של הודעה:")
        for key in msg.__dict__:
            if not key.startswith("_"):
                print(f"  - {key}")
    else:
        print("אין הודעות במערכת")
