"""Eight callers at the door of the orders service. Guess first, then see who gets in."""
import base64
import json
import sys
import time

import httpx
from joserfc import jwt
from joserfc.jwk import RSAKey

from oauth import inside, sign_in

DOOR = "http://localhost:8102"


def changed(token, **new):
    """Rewrite what is inside, and keep the old signature."""
    head, _, signature = token.split(".")
    body = base64.urlsafe_b64encode(json.dumps(inside(token) | new).encode()).rstrip(b"=").decode()
    return f"{head}.{body}.{signature}"


good = sign_in("bayline", "2468")
other = sign_in("northpier", "1357")
reader = sign_in("bayline", "2468", scope="orders.read")
own_key = RSAKey.generate_key(2048, {"kid": "today"}, private=True)
forged = jwt.encode({"alg": "RS256", "kid": "today"}, inside(good) | {"sub": "Northpier Dairy"}, own_key)
nothing = ".".join([base64.urlsafe_b64encode(b'{"alg":"none"}').decode().rstrip("="), good.split(".")[1], ""])

READ, PAY = ("GET", "/orders/4101"), ("POST", "/refunds")
CALLERS = [
    ("Bayline opens its own order", READ, good, 200),
    ("Northpier opens the same order", READ, other, 404),
    ("Somebody without a token", READ, None, 401),
    ("Bayline writes another name into its token", ("GET", "/orders/4202"), changed(good, sub="Northpier Dairy"), 401),
    ("Bayline makes its token last a year longer", READ, changed(good, exp=int(time.time()) + 31536000), 401),
    ("A stranger signs a token with an own key", ("GET", "/orders/4202"), forged, 401),
    ("A token that says: no signature needed", READ, nothing, 401),
    ("A token for reading asks for a refund", PAY, reader, 403),
]
right = asked = 0
for name, (method, path), token, want in CALLERS:
    guess = ""
    while guess not in ("y", "n"):
        guess = input(f"\n{name}\n  Does the door open? y or n: ").strip().lower()
    try:
        reply = httpx.request(method, DOOR + path, headers={"Authorization": f"Bearer {token}"} if token else {},
                              json={"order_number": "4103", "dollars": 18} if method == "POST" else None)
    except httpx.TransportError:
        sys.exit("The orders service is not running. Run this first: bash ~/pellworth-safe/start2.sh")
    opened = reply.status_code == 200
    asked += (guess == "y") == opened
    right += reply.status_code == want
    print(f"  {'It opens' if opened else 'It stays shut'} ({reply.status_code}{'' if opened else ', ' + reply.json()['detail']})")
print(f"\nYou guessed {asked} of 8. The door did the right thing {right} of 8 times.")
