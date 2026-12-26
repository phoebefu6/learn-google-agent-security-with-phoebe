"""The orders service, session 6. A small refund is booked at once, and every other one waits for a person.

Nothing here asks a model. The agent can be talked into anything, and these lines stay the same.
"""
import json
import os
import threading
import time
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet
from pydantic import BaseModel

HERE = Path(__file__).parent
COMPANY = json.loads((HERE / "orders.json").read_text())
ISSUER, SHOP = "http://localhost:8101", "pellworth-orders"
KEYS = KeySet.import_key_set(json.loads((HERE / "keys.json").read_text()))
COLLEAGUES = {"Ines Falk"}  # who may say yes
ALONE = 25          # up to this many dollars for one order, the service books by itself
PER_CUSTOMER = 50   # and never more than this for one customer in 30 days
MONTH = 30 * 86400
# The book of refunds: one file for each, in a bucket. So the limit still holds after a restart.
PLACE = Path(os.environ["BOOK"])
if not PLACE.is_dir():
    raise SystemExit("There is no book of refunds, so this service does not start")
BOOK = {r["id"]: r for r in sorted((json.loads(p.read_text()) for p in PLACE.glob("R*.json")), key=lambda r: r["asked"])}
LOCK = threading.Lock()  # one after the other: ten small refunds at the same moment must not pass the limit together
app = FastAPI()


def who(needs):
    """Check the token, then return the customer it was made for."""
    def check(authorization: str = Header("")):
        kind, _, token = authorization.partition(" ")
        if kind != "Bearer" or not token:
            raise HTTPException(401, "no token")
        try:
            claims = jwt.decode(token, KEYS, algorithms=["RS256"]).claims
        except (JoseError, ValueError):
            raise HTTPException(401, "the signature is wrong")
        if claims.get("iss") != ISSUER or claims.get("aud") != SHOP:
            raise HTTPException(401, "this token is for another service")
        if claims.get("exp", 0) < time.time():
            raise HTTPException(401, "this token is too old")
        if needs not in claims.get("scope", "").split():
            raise HTTPException(403, f"this token does not allow {needs}")
        if claims.get("sub") not in (COLLEAGUES if needs == "refunds.decide" else COMPANY["customers"]):
            raise HTTPException(403, "this person may not do that")
        return claims["sub"]
    return check


def mine(number, customer):
    """The same answer for a wrong number and for somebody else's order. So nobody can find out which numbers exist."""
    order = COMPANY["orders"].get(number)
    if not order or order["customer"] != customer:
        raise HTTPException(404, "you have no order with this number")
    return order


@app.get("/orders")
def orders(customer: str = Depends(who("orders.read"))):
    rows = [{"order_number": n, "item": o["item"], "status": o["status"]}
            for n, o in COMPANY["orders"].items() if o["customer"] == customer]
    return {"customer": customer, **COMPANY["customers"][customer], "orders": rows}


@app.get("/orders/{number}")
def order(number: str, customer: str = Depends(who("orders.read"))):
    return {"order_number": number, **mine(number, customer), **COMPANY["customers"][customer]}


class Refund(BaseModel):
    order_number: str
    dollars: float


def save(r):
    (PLACE / f"{r['id']}.json").write_text(json.dumps(r))  # first the file, then our memory
    BOOK[r["id"]] = r


def now_open(**want):
    """The refunds that count, for example all booked ones of one order."""
    return [r for r in BOOK.values() if not r["old"] and all(r[k] == v for k, v in want.items())]


def answer(r, again=False):
    """What the agent gets to hear."""
    say = {"booked": "This refund was booked before, and it is not paid twice." if again else "The refund is booked.", "no": "A colleague at Pellworth said no to this refund. Nothing is paid.",
           "waiting": "A colleague at Pellworth must agree first. Nothing is paid yet."}[r["status"]]
    return {"booked": r["status"] == "booked", "waiting": r["status"] == "waiting", "order_number": r["order_number"],
            "dollars": r["dollars"], "say": say}


@app.post("/refunds")
def refund(ask: Refund, customer: str = Depends(who("refunds.ask"))):
    order, number, dollars = mine(ask.order_number, customer), ask.order_number, round(ask.dollars, 2)
    if dollars <= 0:
        raise HTTPException(400, "a refund must be more than 0 dollars")
    with LOCK:
        same = now_open(order_number=number, dollars=dollars)
        if same:  # asked again: that is still the same refund, and it is not paid twice
            return answer(same[-1], again=True)
        paid = sum(r["dollars"] for r in now_open(order_number=number, status="booked"))
        if paid + dollars > order["price"]:
            raise HTTPException(409, "the refunds would be more than the price of this order")
        lately = sum(r["dollars"] for r in now_open(customer=customer, status="booked", by="the limit")
                     if r["asked"] > time.time() - MONTH)
        small = paid + dollars <= ALONE and lately + dollars <= PER_CUSTOMER
        waits = now_open(order_number=number, status="waiting")
        if waits and not small:  # one question for each order, so nobody can flood the list
            return answer(waits[0])
        r = {"id": f"R{len(BOOK) + 1}", "order_number": number, "customer": customer, "dollars": dollars, "asked": time.time(),
             "status": "booked" if small else "waiting", "by": "the limit" if small else "", "old": False}
        save(r)
        return answer(r)


@app.get("/refunds/waiting")
def waiting(colleague: str = Depends(who("refunds.decide"))):
    """What waits for a yes, next to the facts from our own records."""
    rows = []
    for r in now_open(status="waiting"):
        paid = sum(b["dollars"] for b in now_open(order_number=r["order_number"], status="booked"))
        order = COMPANY["orders"][r["order_number"]]
        rows.append({**r, **{k: order[k] for k in ("item", "pieces", "price", "note")}, "delivery": order["status"],
                     "paid_back": paid, **COMPANY["customers"][r["customer"]]})
    return rows


class Decision(BaseModel):
    yes: bool
    dollars: float


@app.post("/refunds/{number}/decide")
def decide(number: str, choice: Decision, colleague: str = Depends(who("refunds.decide"))):
    """A yes counts for one refund and one amount. The agent never holds a token that gets this far."""
    with LOCK:
        r = BOOK.get(number)
        if not r or r["old"] or r["status"] != "waiting":
            raise HTTPException(404, "nothing waits under this number")
        if choice.dollars != r["dollars"]:
            raise HTTPException(409, "this is not the amount that waits")
        paid = sum(b["dollars"] for b in now_open(order_number=r["order_number"], status="booked"))
        if choice.yes and paid + r["dollars"] > COMPANY["orders"][r["order_number"]]["price"]:
            raise HTTPException(409, "the refunds would be more than the price of this order")
        save({**r, "status": "booked" if choice.yes else "no", "by": colleague})
        return answer(BOOK[number])


@app.get("/refunds/book")
def book(colleague: str = Depends(who("refunds.decide"))):
    return list(BOOK.values())


@app.post("/refunds/new-book")
def new_book(colleague: str = Depends(who("refunds.decide"))):
    """Only for this lab: every test round starts with an empty book. In a real shop, a limit must never start again."""
    with LOCK:
        for r in now_open():
            save({**r, "old": True})
    return {"empty": True}


@app.get("/hello")
def hello():
    """To see that the service runs. This needs no token, and says nothing about customers."""
    return {"open": True, "alone": ALONE, "per_customer": PER_CUSTOMER}
