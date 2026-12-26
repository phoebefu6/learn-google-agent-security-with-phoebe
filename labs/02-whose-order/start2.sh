#!/usr/bin/env bash
# Starts the sign-in service and the orders service in this Cloud Shell. Safe to run again. It costs nothing.
set -uo pipefail
cd "$HOME/pellworth-safe" || exit 1
# The orders move out of the agent's folder, into the service that guards them.
[ -f desk/company.json ] && mv desk/company.json shop/company.json
[ -f shop/company.json ] || { echo "STOPPED: company.json is missing. Do step 3 of session 1 again"; exit 1; }
for name in signin orders; do
  # Stop our own old one only: after a restart of Cloud Shell, its number can belong to another program.
  [ -f "$name.pid" ] && ps -o command= -p "$(cat "$name.pid")" 2>/dev/null | grep -q "shop.$name" && kill "$(cat "$name.pid")"
done
sleep 1
up() { for _ in $(seq 40); do curl -sf "$1" > /dev/null && return 0; sleep 0.5; done; return 1; }
start() {  # start NAME PORT PATH
  nohup .venv/bin/python -m uvicorn "shop.$1:app" --host 127.0.0.1 --port "$2" > "$1.log" 2>&1 &
  echo $! > "$1.pid"
  up "http://localhost:$2/$3" && kill -0 "$(cat "$1.pid")" 2>/dev/null && return 0
  echo "STOPPED: $1 did not start. The last lines of its log:"; tail -5 "$1.log"; exit 1
}
start signin 8101 keys
start orders 8102 rules/returns
echo "READY. Sign-in is on port 8101, and orders are on port 8102."
echo "If Cloud Shell closes, both stop. Then run this script again."
