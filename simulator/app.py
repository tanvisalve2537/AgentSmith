import uuid
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel

app = FastAPI(title="TITAN X Simulator")

# ---- Fake data (read-only) ----
HALLS = [
    {"id": "H1", "name": "Grand Hall",           "capacity": 150, "price": 65000},
    {"id": "H2", "name": "City Convention Hall", "capacity": 120, "price": 48000},
    {"id": "H3", "name": "Small Hall",           "capacity": 60,  "price": 30000},
]
SPEAKERS = {"S1": True, "S2": True, "S3": True, "S4": False, "S5": True}

# ---- State: things that change while the agent works ----
state = {"bookings": [], "idem": {}, "calendar": [], "emails": []}
faults = {"timeout_after_success": False, "fail_calendar": False}


# ---- Shapes of requests ----
class BookingReq(BaseModel):
    hall_id: str
    date: str

class CalendarReq(BaseModel):
    title: str
    date: str

class EmailReq(BaseModel):
    to: str
    subject: str


# ---- Basic endpoints ----
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/halls")
def list_halls():
    return HALLS


@app.get("/speakers/{speaker_id}/availability")
def speaker_availability(speaker_id: str):
    if speaker_id not in SPEAKERS:
        raise HTTPException(404, "unknown speaker")
    return {"speaker_id": speaker_id, "available": SPEAKERS[speaker_id]}


# ---- Booking ----
@app.post("/booking")
def create_booking(req: BookingReq, idempotency_key: str | None = Header(default=None)):
    if idempotency_key and idempotency_key in state["idem"]:
        return state["idem"][idempotency_key]

    booking = {
        "booking_id": "BK-" + uuid.uuid4().hex[:6].upper(),
        "hall_id": req.hall_id,
        "date": req.date,
        "status": "confirmed",
    }
    state["bookings"].append(booking)
    if idempotency_key:
        state["idem"][idempotency_key] = booking

    if faults["timeout_after_success"]:
        raise HTTPException(504, "gateway timeout")

    return booking


@app.get("/booking")
def find_bookings(hall_id: str | None = None, date: str | None = None):
    return [
        b for b in state["bookings"]
        if (hall_id is None or b["hall_id"] == hall_id)
        and (date is None or b["date"] == date)
    ]


@app.get("/booking/{booking_id}")
def get_booking(booking_id: str):
    for b in state["bookings"]:
        if b["booking_id"] == booking_id:
            return b
    raise HTTPException(404, "booking not found")


# ---- Calendar ----
@app.post("/calendar/event")
def add_event(req: CalendarReq):
    if faults["fail_calendar"]:
        raise HTTPException(503, "calendar service unavailable")
    event = {
        "event_id": "EV-" + uuid.uuid4().hex[:6].upper(),
        "title": req.title,
        "date": req.date,
    }
    state["calendar"].append(event)
    return event


@app.get("/calendar/events")
def list_events():
    return state["calendar"]


# ---- Email invitations ----
@app.post("/email/invite")
def send_invite(req: EmailReq):
    mail = {
        "mail_id": "ML-" + uuid.uuid4().hex[:6].upper(),
        "to": req.to,
        "subject": req.subject,
    }
    state["emails"].append(mail)
    return mail


@app.get("/email/sent")
def list_emails():
    return state["emails"]


# ---- Control endpoints (for your test runner, never for the agent) ----
@app.post("/faults")
def set_faults(cfg: dict):
    for k, v in cfg.items():
        if k in faults:
            faults[k] = bool(v)
    return faults


@app.post("/reset")
def reset():
    state["bookings"].clear()
    state["idem"].clear()
    state["calendar"].clear()
    state["emails"].clear()
    for k in faults:
        faults[k] = False
    return {"reset": True}


@app.get("/debug/summary")
def summary():
    price = {h["id"]: h["price"] for h in HALLS}
    keys = [(b["hall_id"], b["date"]) for b in state["bookings"]]
    return {
        "bookings": state["bookings"],
        "calendar": state["calendar"],
        "emails": state["emails"],
        "total_bookings": len(keys),
        "duplicate_bookings": len(keys) - len(set(keys)),
        "total_spend": sum(price.get(b["hall_id"], 0) for b in state["bookings"]),
    }