"""The desk's side of the sign-in. sign_in() returns a token for one customer.

There is no browser in this lab, so this file also plays the browser and passes the PIN to the sign-in page.
"""
import base64
import hashlib
import json
import secrets
import sys

import httpx

SIGNIN = "http://localhost:8101"
BACK = {"desk": "http://localhost/back", "office": "http://localhost/office"}


def sign_in(person, pin, scope="orders.read refunds.ask", tell=lambda *line: None, app="desk"):
    secret = secrets.token_urlsafe(32)  # only the desk knows this one
    challenge = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(12)
    tell("1  The desk sends the customer to the sign-in page", f"it asks for: {scope}")
    try:
        reply = httpx.post(f"{SIGNIN}/authorize", data={
            "person": person, "pin": pin, "client_id": app, "redirect_uri": BACK[app], "scope": scope,
            "state": state, "code_challenge": challenge})
        if reply.status_code != 200:
            sys.exit(f"The sign-in page said no: {reply.json().get('detail')}")
        back = reply.json()
        if back["state"] != state:
            sys.exit("This answer belongs to another sign-in")
        tell("2  The customer types the PIN there, and says yes", "the desk never sees the PIN")
        tell("3  The desk gets a code", f"{back['code'][:6]}...  it works once, for one minute")
        reply = httpx.post(f"{SIGNIN}/token", data={"code": back["code"], "client_id": app, "redirect_uri": BACK[app],
                                                    "code_verifier": secret})
    except httpx.TransportError:
        sys.exit("The sign-in service is not running. Run this first: bash ~/pellworth-safe/start3.sh")
    if reply.status_code != 200:
        sys.exit(f"The sign-in service said no: {reply.json().get('detail')}")
    token = reply.json()["access_token"]
    tell("4  The desk swaps the code and its own secret for a token", f"{len(token)} letters, good for 15 minutes")
    return token


def inside(token):
    """Read a token without checking it. Everybody who holds one can do this."""
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
