"""The orders service, now on Cloud Run. It asks the token whose orders you may see, and never the text.

Two things are new. It knows the public key of the sign-in service from a file, and what Pellworth paid is not here.
"""
import json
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
        if claims.get("sub") not in COMPANY["customers"]:
            raise HTTPException(403, "unknown customer")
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


@app.post("/refunds")
def refund(ask: Refund, customer: str = Depends(who("refunds.ask"))):
    """It does not look at the amount yet. That lock comes in session 6."""
    mine(ask.order_number, customer)
    return {"booked": True, "order_number": ask.order_number, "dollars": ask.dollars}


@app.get("/hello")
def hello():
    """To see that the service runs. This needs no token, and says nothing about customers."""
    return {"open": True}
