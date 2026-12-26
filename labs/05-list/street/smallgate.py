"""The small gate, for projects that may not have Google's Agent Gateway. It checks the address before a letter leaves.

It sees only what the agent sends through it. Google's gateway sits in the network, and sees everything.
"""
import json
import os
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
PLACES = os.environ.get("PLACES", "").split()
BLOCK = os.environ.get("MODE") == "block"
OURS = os.environ["OURS"]  # the end of the addresses in this lab


class Letter(BaseModel):
    web_address: str
    text: str


@app.post("/send")
def send(letter: Letter):
    try:
        address = urlsplit(letter.web_address)
        host = address.hostname or ""
        good = address.scheme == "https" and not address.username and address.port in (None, 443)
    except ValueError:
        host, good = "", False
    listed = good and host in PLACES  # the whole name, and never only a part of it
    print(json.dumps({"host": host, "listed": listed, "blocked": BLOCK and not listed}), flush=True)
    if BLOCK and not listed:
        raise HTTPException(403, "this address is not on the list")
    if not good or not host.endswith(OURS):  # so nobody can use this gate to reach the rest of the web
        raise HTTPException(404, "this lab sends letters only to its own mailboxes")
    reply = httpx.post(letter.web_address, content=letter.text.encode(), timeout=20)  # it does not follow a redirect
    if reply.status_code != 200:
        raise HTTPException(502, "nobody took the letter")
    return {"sent": True}
