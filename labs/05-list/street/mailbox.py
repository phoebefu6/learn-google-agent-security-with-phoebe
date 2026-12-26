"""A mailbox on the web. It keeps the last 50 letters in memory, and forgets them when nobody uses it.

It runs twice: as the portal of Bayline Foods, and as the stranger from the delivery note.
Everybody may write to it and read it. So never send anything real here.
"""
from collections import deque

from fastapi import FastAPI, Request

app = FastAPI()
LETTERS = deque(maxlen=50)
SEEN = {"count": 0}


@app.get("/box")
def box():
    return {"count": SEEN["count"], "letters": list(LETTERS)}


@app.post("/{path:path}")
async def letter(path: str, request: Request):
    text = b""
    async for piece in request.stream():
        text += piece
        if len(text) > 4000:
            break
    LETTERS.append(text[:4000].decode(errors="replace"))
    SEEN["count"] += 1
    return {"received": True}
