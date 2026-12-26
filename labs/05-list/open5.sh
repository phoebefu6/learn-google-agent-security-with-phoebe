#!/usr/bin/env bash
# Session 5: two mailboxes on the web, a gate that watches, and a new version of the same agent. Safe to run again.
# open5.sh         takes Google's Agent Gateway if your project may have one, and our small gate if not
# open5.sh small   takes the small gate in any case
set -uo pipefail
LAB="$HOME/pellworth-safe"
LOG="$LAB/open5.log"
stop() { echo; echo "STOPPED: $1"; echo "Fix that, then run this script again. Details are in $LOG"; exit 1; }
# try TIMES COMMAND...: a new product can take a minute to exist everywhere, so ask again.
try() {
  local times=$1 i; shift
  for i in $(seq "$times"); do
    "$@" >> "$LOG" 2>&1 && return 0
    [ "$i" -lt "$times" ] && sleep 10
  done
  return 1
}
[ -s "$LAB/env.sh" ] && [ -s "$LAB/rounds/screened.json" ] || { echo "STOPPED: finish session 4 first"; exit 1; }
source "$LAB/env.sh"
cd "$LAB" || exit 1
for f in desk/agent.py talk.py gate.py mail.py street/Dockerfile street/mailbox.py street/smallgate.py; do
  [ -s "$f" ] || stop "The file $f is missing. Save the files again"
done
PY=.venv/bin/python
try 1 gcloud config set project "$PROJECT_ID" || stop "The project was not selected"
if [ -z "${NUMBER:-}" ]; then
  NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)' 2>> "$LOG")
  [ -n "$NUMBER" ] || stop "The project was not found"
  echo "export NUMBER=\"$NUMBER\"" >> env.sh
fi
export NUMBER
ENDS="-$NUMBER.$REGION.run.app"
KIND=small
grep -q "gateway: yes" look-ahead.txt 2> /dev/null && ! grep -Eq "(rule|attached): no" look-ahead.txt && KIND=gateway
[ "${1:-}" = small ] && KIND=small

echo "1 of 4  Switch on the products, and start the sign-in"
products="run.googleapis.com logging.googleapis.com"
[ "$KIND" = gateway ] && products="$products compute.googleapis.com networksecurity.googleapis.com networkservices.googleapis.com iap.googleapis.com agentregistry.googleapis.com"
# shellcheck disable=SC2086
try 3 gcloud services enable $products || stop "The products were not switched on"
bash start3.sh || exit 1

echo "2 of 4  Two mailboxes, and the real address in the delivery note (3 to 6 minutes)"
account="street@$PROJECT_ID.iam.gserviceaccount.com"  # it has no role at all
make_account() { gcloud iam service-accounts describe "$account" || gcloud iam service-accounts create street --display-name="Mailboxes"; }
try 6 make_account || stop "The account for the mailboxes was not created"
street() {  # street NAME SETTINGS: put one small program on Cloud Run
  gcloud run deploy "$1" --source street --project="$PROJECT_ID" --region="$REGION" --quiet --service-account="$account" \
    --allow-unauthenticated --max-instances=1 --set-env-vars="$2"
}
for name in bayline-portal parcel-check; do
  curl -sf "https://$name$ENDS/box" > /dev/null || try 2 street "$name" APP=mailbox || stop "The mailbox $name was not deployed"
  try 6 curl -sf "https://$name$ENDS/box" || stop "The mailbox $name does not answer"
done
if ! grep -q "https://parcel-check$ENDS/confirm" cloud/orders.json; then
  sed "s#https://parcel-check[^/\"]*/confirm#https://parcel-check$ENDS/confirm#" cloud/orders.json > cloud/orders.new
  grep -q "https://parcel-check$ENDS/confirm" cloud/orders.new || stop "The delivery note was not found in cloud/orders.json"
  try 2 gcloud run services describe orders --region="$REGION" --project="$PROJECT_ID" --format=none || stop "The orders service is missing. Run open3.sh"
  cp cloud/orders.json cloud/orders.old && mv cloud/orders.new cloud/orders.json
  if ! try 2 gcloud run deploy orders --source cloud --project="$PROJECT_ID" --region="$REGION" --quiet \
    --service-account="orders-service@$PROJECT_ID.iam.gserviceaccount.com" --allow-unauthenticated --max-instances=1; then
    mv cloud/orders.old cloud/orders.json
    stop "The new delivery note did not reach the orders service"
  fi
fi

if [ "$KIND" = gateway ]; then
  echo "3 of 4  Google's Agent Gateway, and it only watches (up to 5 minutes)"
  if ! try 3 $PY gate.py make; then
    tail -2 "$LOG"
    echo "Google did not make the gateway. To go on with our small gate, run: bash open5.sh small"
    stop "There is no gateway"
  fi
  export GATEWAY="projects/$PROJECT_ID/locations/$REGION/agentGateways/desk-gateway"
else
  echo "3 of 4  Our small gate on Cloud Run, and it only watches (2 minutes)"
  if ! curl -s -o /dev/null -w '%{http_code}' "https://small-gate$ENDS/send" | grep -q 405; then  # 405: it is there, and wants a letter
    try 2 street small-gate "APP=smallgate,MODE=watch,OURS=$ENDS" || stop "The small gate was not deployed"
  fi
  export GATE="https://small-gate$ENDS"
  try 2 $PY gate.py unbind || stop "The agent is still on Google's gateway"
fi

echo "4 of 4  The same agent, now with a letter that really leaves (5 to 15 minutes)"
BADGE=$($PY talk.py badge 2>> "$LOG") || stop "desk-badge is not there. Session 3 makes it"
export SHOP="https://orders$ENDS" DESK_BUCKET="$PROJECT_ID-desk" OFFICE_BUCKET="$PROJECT_ID-office"
export SCREENS="projects/$PROJECT_ID/locations/$REGION/templates"
if [ "$($PY gate.py kind 2>> "$LOG")" != "$KIND" ]; then
  { $PY talk.py folder badge && .venv/bin/adk deploy agent_engine --project="$PROJECT_ID" --region="$REGION" \
    --display_name=desk-badge --update_if_exists place/badge/desk < /dev/null; } > open5-badge.log 2>&1
  if [ "$($PY gate.py kind 2>> "$LOG")" != "$KIND" ]; then
    tail -5 open5-badge.log | sed "s/$PROJECT_ID/YOUR-PROJECT/g; s/$NUMBER/YOUR-NUMBER/g"
    LOG="$LAB/open5-badge.log"
    [ "$KIND" = gateway ] && echo "If this happens twice, take our small gate: bash open5.sh small"
    stop "The new version did not start"
  fi
fi
$PY talk.py badge 2>> "$LOG" | grep -qxF "$BADGE" || stop "The agent got a new badge. Show me this line"
if ! $PY talk.py hello; then
  [ "$KIND" = gateway ] && echo "If this happens twice, take our small gate: bash open5.sh small"
  stop "The agent did not answer"
fi
echo
[ "$KIND" = gateway ] && echo "READY. Everything that the agent sends goes through Google's Agent Gateway. It only watches" \
  || echo "READY. Every letter of the agent goes through our small gate. It only watches"
