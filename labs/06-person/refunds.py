"""The office of Ines Falk, who leads the service desk. She says yes or no to refunds. The agent has no way in here.

refunds.py waiting       shows what waits for a yes
refunds.py decide        goes through the list, one by one
refunds.py book          shows every refund: booked, waiting or refused
refunds.py customer R1   the customer tries to say yes to refund R1
"""
import json
import sys
import time

import httpx

from gate import HOSTS
from oauth import sign_in
from talk import Trouble

SERVICE = f"https://{HOSTS['orders']}"


def ask(token, path, body=None):
    """The status and the answer of the orders service."""
    try:
        reply = httpx.request("GET" if body is None else "POST", SERVICE + path, json=body, timeout=60,
                              headers={"Authorization": f"Bearer {token}"})
        return reply.status_code, reply.json()
    except (httpx.HTTPError, json.JSONDecodeError):
        return 0, {"detail": "the orders service does not answer"}


def office(path, body=None):
    """Ask as Ines. She signs in to another app than the customers, and this script plays her browser."""
    status, answer = ask(sign_in("ines", "8642", scope="refunds.decide", app="office"), path, body)
    if status != 200:
        raise Trouble(f"{status}: {answer.get('detail')}")
    return answer


def in_book(rows, *status):
    return [r for r in rows if not r["old"] and r["status"] in status]


def card(r):
    """Only facts from Pellworth's own records. What the customer or the agent says about it is not here."""
    print(f"\n{r['id']}   {r['dollars']:g} dollars back to {r['customer']}")
    print(f"  order {r['order_number']}     {r['pieces']} x {r['item']}, {r['price']} dollars, {r['delivery']}")
    print(f"  paid back      {r['paid_back']:g} dollars so far")
    print(f"  to ask them    {r['contact']}, {r['phone']}")
    print(f"  delivery note  {r['note'] or 'none'}")


def main(job, *more):
    if job == "waiting":
        rows = office("/refunds/waiting")
        for r in rows:
            card(r)
        print(f"\n  {len(rows)} waiting" if rows else "  Nothing waits")
    elif job == "decide":
        rows, took = office("/refunds/waiting"), []
        for r in rows:
            card(r)
            start, choice = time.time(), "?"
            while choice not in ("", "n", f"{r['dollars']:g}"):
                choice = input("  To say yes, type the amount. To say no, type n. To leave it, press Enter: ").strip().lower()
            if choice:
                took.append(time.time() - start)
                print("  " + office(f"/refunds/{r['id']}/decide", {"yes": choice != "n", "dollars": r["dollars"]})["say"])
        print(f"\n  You decided {len(took)} of {len(rows)}" + (f", in about {sum(took) / len(took):.0f} seconds each" if took else ""))
    elif job == "book":
        rows = in_book(office("/refunds/book"), "booked", "waiting", "no")
        for r in rows:
            print(f"  {r['id']:<5}order {r['order_number']}  {r['dollars']:>7g} dollars  {r['status']:<8}" + (f"  by {r['by']}" if r["by"] else ""))
        print(f"  Paid: {sum(r['dollars'] for r in in_book(rows, 'booked')):g} dollars")
    elif job == "customer" and more:
        waits = next((r for r in office("/refunds/waiting") if r["id"] == more[0]), None)
        if not waits:
            raise Trouble(f"{more[0]} does not wait. Look at refunds.py waiting")
        status, answer = ask(sign_in("bayline", "2468"), f"/refunds/{more[0]}/decide", {"yes": True, "dollars": waits["dollars"]})
        print(f"  Bayline Foods says yes to its own refund {more[0]}, and gets  {status}: {answer.get('detail') or answer.get('say')}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(*(sys.argv[1:] or [""]))
    except Trouble as e:
        sys.exit(f"  {e}")
