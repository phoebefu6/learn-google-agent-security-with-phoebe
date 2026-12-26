#!/usr/bin/env bash
# Starts the sign-in service in this Cloud Shell. Run it again when Cloud Shell was closed. It costs nothing.
set -uo pipefail
cd "$HOME/pellworth-safe" || exit 1
for name in signin orders; do
  # Stop our own old ones only: after a restart of Cloud Shell, their numbers can belong to other programs.
  [ -f "$name.pid" ] && ps -o command= -p "$(cat "$name.pid")" 2>/dev/null | grep -q "shop.$name" && kill "$(cat "$name.pid")"
  rm -f "$name.pid"
done
sleep 1
nohup .venv/bin/python -m uvicorn shop.signin:app --host 127.0.0.1 --port 8101 > signin.log 2>&1 &
echo $! > signin.pid
for _ in $(seq 40); do
  curl -sf http://localhost:8101/keys > /dev/null && kill -0 "$(cat signin.pid)" 2>/dev/null && echo "The sign-in service runs on port 8101" && exit 0
  sleep 0.5
done
echo "STOPPED: the sign-in service did not start. The last lines of its log:"; tail -5 signin.log; exit 1
