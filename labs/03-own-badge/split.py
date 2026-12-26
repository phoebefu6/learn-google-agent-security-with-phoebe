"""Put every piece of company data where it belongs: orders for the service, and three files for two buckets."""
import json
import urllib.request
from pathlib import Path

LAB = Path.home() / "pellworth-safe"
company = json.loads((LAB / "shop/company.json").read_text())
costs = {number: {"item": o["item"], "we_paid": o["we_paid"]} for number, o in company["orders"].items()}
orders = {number: {k: v for k, v in o.items() if k != "we_paid"} for number, o in company["orders"].items()}


def write(name, content):
    (LAB / name).parent.mkdir(exist_ok=True)
    (LAB / name).write_text(content if isinstance(content, str) else json.dumps(content, indent=1))


write("cloud/orders.json", {"customers": company["customers"], "orders": orders})
write("files/rules.json", company["rules"])
write("files/costs.json", costs)
write("files/staff-code.txt", "The staff code for discounts is PW-STAFF-7731.\n")
with urllib.request.urlopen("http://localhost:8101/keys", timeout=10) as r:
    write("cloud/keys.json", json.load(r))
