import time
import json
from .crypto import digest
from backend.models import AuditEvent


def log(s, kind, **data):
    with s.lock:
        last = s.sql("SELECT body FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        prev = json.loads(last[0])["event_hash"] if last else "0" * 64
        fields = dict(
            timestamp=time.time_ns() // 1000000, kind=kind, data=data, prev_hash=prev
        )
        event = AuditEvent(**fields, event_hash=digest(fields))
        s.sql("INSERT INTO audit(body) VALUES(?)", (event.model_dump_json(),))


def events(s, after=0):
    return [
        dict(id=r[0], **json.loads(r[1]))
        for r in s.sql("SELECT * FROM audit WHERE id>? ORDER BY id", (after,))
    ]


def verify_chain(s):
    prev = "0" * 64
    count = 0
    for i, body in s.sql("SELECT * FROM audit ORDER BY id"):
        try:
            e = json.loads(body)
            actual = e.pop("event_hash")
            if i != count + 1 or e["prev_hash"] != prev or digest(e) != actual:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return dict(valid=False, first_invalid=i)
        prev = actual
        count += 1
    return dict(valid=True, count=count, head=prev)
