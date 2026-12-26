"""A small sign-in service that speaks OAuth 2.0: a code with PKCE first, then a token that lives 15 minutes.

For learning only. At work, use a sign-in service that somebody maintains, and never write your own.
"""
import base64
import hashlib
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException
from joserfc import jwt
from joserfc.jwk import RSAKey

ISSUER, SHOP = "http://localhost:8101", "pellworth-orders"
CUSTOMER, COLLEAGUE = {"orders.read", "refunds.ask"}, {"refunds.decide"}
PEOPLE = {"bayline": ("Bayline Foods", "2468", CUSTOMER), "northpier": ("Northpier Dairy", "1357", CUSTOMER),
          "ines": ("Ines Falk", "8642", COLLEAGUE)}  # all invented. Ines leads the service desk
# Who may ask for tokens, where the code may go, and what such a token may allow at most.
# The desk, where the agent works, can never get a token that says yes to a refund. Not even for Ines.
APPS = {"desk": ("http://localhost/back", CUSTOMER), "office": ("http://localhost/office", COLLEAGUE)}
KEY_FILE = Path.home() / "pellworth-safe/signin-key.pem"
codes = {}
app = FastAPI()


def our_key():
    """New in session 3: the key stays the same after a restart, because the service on Cloud Run knows its public half."""
    if not KEY_FILE.exists():
        KEY_FILE.touch(mode=0o600)
        KEY_FILE.write_bytes(RSAKey.generate_key(2048, private=True).as_pem(private=True))
    return RSAKey.import_key(KEY_FILE.read_bytes(), {"kid": "today"})


KEY = our_key()


def no(why):
    raise HTTPException(400, why)


@app.post("/authorize")
def authorize(person: str = Form(), pin: str = Form(), client_id: str = Form(), redirect_uri: str = Form(),
              scope: str = Form(), state: str = Form(), code_challenge: str = Form()):
    """The customer signs in here, on our page. The desk never sees the PIN."""
    address, app_may = APPS.get(client_id, ("", set()))
    if not address or address != redirect_uri:
        no("unknown app or address")
    name, right_pin, person_may = PEOPLE.get(person, ("", "", set()))
    if not name or not secrets.compare_digest(pin.encode(), right_pin.encode()):
        no("wrong name or PIN")
    if not set(scope.split()) <= app_may & person_may:
        no(f"this person, in this app, may not get {scope}")
    code = secrets.token_urlsafe(24)
    codes[code] = {"name": name, "client": client_id, "to": redirect_uri, "scope": scope,
                   "challenge": code_challenge, "until": time.time() + 60}
    return {"code": code, "state": state}


@app.post("/token")
def token(code: str = Form(), client_id: str = Form(), redirect_uri: str = Form(), code_verifier: str = Form()):
    """The desk swaps the code for a token. A code works once, for one minute, and only with its secret."""
    given = codes.pop(code, None)
    proof = base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest()).rstrip(b"=").decode()
    if (not given or given["until"] < time.time() or given["client"] != client_id or given["to"] != redirect_uri
            or not secrets.compare_digest(given["challenge"], proof)):
        no("this code is not valid")
    now = int(time.time())
    claims = {"iss": ISSUER, "sub": given["name"], "aud": SHOP, "scope": given["scope"], "azp": client_id,
              "iat": now, "exp": now + 900}
    return {"access_token": jwt.encode({"alg": "RS256", "kid": "today"}, claims, KEY), "token_type": "Bearer", "expires_in": 900}


@app.get("/keys")
def keys():
    """The public half of the key. Anybody may check a signature with it, and nobody can sign with it."""
    return {"keys": [KEY.as_dict(private=False)]}
