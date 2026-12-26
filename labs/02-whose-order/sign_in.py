"""Sign in as a customer, and see every step: sign_in.py bayline"""
import json
import sys
import time

from oauth import inside, sign_in

if len(sys.argv) != 2:
    sys.exit("Say who signs in: sign_in.py bayline")
pin = input(f"The sign-in page asks for the PIN of {sys.argv[1]}: ").strip()
token = sign_in(sys.argv[1], pin, tell=lambda what, more: print(f"{what}\n     {more}"))
print("5  Inside the token, for everybody to read:")
claims = inside(token)
WORDS = {"iss": "who made it", "sub": "for which customer", "aud": "for which service", "scope": "what it allows",
         "azp": "which app asked", "iat": "made at", "exp": "good until"}
for key, value in claims.items():
    value = time.strftime("%H:%M:%S", time.localtime(value)) if key in ("iat", "exp") else json.dumps(value)
    print(f"     {key:<6}{value:<28}{WORDS[key]}")
