#!/usr/bin/env bash
# Session 3: the orders on Cloud Run, three files in two buckets, and the same agent twice. Safe to run again.
set -uo pipefail
LAB="$HOME/pellworth-safe"
LOG="$LAB/open3.log"
stop() { echo; echo "STOPPED: $1"; echo "Fix that, then run this script again. Details are in $LOG"; exit 1; }
# try TIMES COMMAND...: a new product or account can take a minute to exist everywhere, so ask again.
try() {
  local times=$1 i; shift
  for i in $(seq "$times"); do
    "$@" >> "$LOG" 2>&1 && return 0
    [ "$i" -lt "$times" ] && sleep 10
  done
  return 1
}
[ -s "$LAB/env.sh" ] && [ -s "$LAB/shop/company.json" ] || { echo "STOPPED: finish session 2 first"; exit 1; }
source "$LAB/env.sh"
cd "$LAB" || exit 1
for f in cloud/Dockerfile cloud/orders.py desk/agent.py shop/signin.py split.py audit.py talk.py; do
  [ -s "$f" ] || stop "The file $f is missing. Save the files again"
done
PY=.venv/bin/python
try 1 gcloud config set project "$PROJECT_ID" || stop "The project was not selected"
NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)' 2>> "$LOG")
[ -n "$NUMBER" ] || stop "The project was not found"

echo "1 of 4  Switch on the products (1 to 2 minutes)"
try 3 gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  iam.googleapis.com storage.googleapis.com logging.googleapis.com || stop "The products were not switched on"

echo "2 of 4  Two buckets with three files, and a log of who reads them"
bash start3.sh || exit 1
try 1 $PY split.py || stop "The files were not written"
DESK="$PROJECT_ID-desk" OFFICE="$PROJECT_ID-office"
bucket() {
  gcloud storage buckets describe "gs://$1" --format=none || gcloud storage buckets create "gs://$1" \
    --project="$PROJECT_ID" --location="$REGION" --uniform-bucket-level-access --public-access-prevention
}
try 6 bucket "$DESK" || stop "The first bucket was not created"
try 6 bucket "$OFFICE" || stop "The second bucket was not created"
try 3 gcloud storage cp files/rules.json "gs://$DESK/" || stop "The rules were not copied"
try 3 gcloud storage cp files/costs.json files/staff-code.txt "gs://$OFFICE/" || stop "The office files were not copied"
try 3 $PY audit.py || stop "The log of file reads was not switched on"

echo "3 of 4  The orders service on Cloud Run (3 to 5 minutes, because Google builds the program first)"
account="orders-service@$PROJECT_ID.iam.gserviceaccount.com"
make_account() {
  gcloud iam service-accounts describe "$account" || gcloud iam service-accounts create orders-service --display-name="The orders service"
}
try 6 make_account || stop "The account for the orders service was not created"
# Everybody may knock at this service. It opens only with a token that our sign-in service has signed.
orders() {
  gcloud run deploy orders --source cloud --project="$PROJECT_ID" --region="$REGION" --quiet \
    --service-account="$account" --allow-unauthenticated --max-instances=1
}
if ! try 1 orders; then
  echo "        The builder has no role yet. Giving it one, then trying again"
  try 6 gcloud projects add-iam-policy-binding "$PROJECT_ID" --role=roles/run.builder --condition=None \
    --member="serviceAccount:$NUMBER-compute@developer.gserviceaccount.com" --format=none || stop "The builder did not get its role"
  sleep 60
  try 2 orders || stop "The orders service was not deployed"
fi
export SHOP="https://orders-$NUMBER.$REGION.run.app" DESK_BUCKET="$DESK" OFFICE_BUCKET="$OFFICE"
try 6 curl -sf "$SHOP/hello" || stop "The orders service does not answer"

echo "4 of 4  The same agent twice, on Agent Runtime (5 to 10 minutes)"
agent() {  # agent NAME: put it there, unless it is there already
  $PY talk.py find "$1" && return 0
  $PY talk.py folder "$1" && .venv/bin/adk deploy agent_engine --project="$PROJECT_ID" --region="$REGION" \
    --display_name="desk-$1" --update_if_exists "place/$1/desk" < /dev/null
}
agent plain >> open3-plain.log 2>&1 & first=$!
agent badge >> open3-badge.log 2>&1 & second=$!
wait "$first"; wait "$second"
for name in plain badge; do
  $PY talk.py find "$name" >> "$LOG" 2>&1 || { tail -5 "open3-$name.log"; LOG="$LAB/open3-$name.log"; stop "The agent desk-$name did not start"; }
done
$PY talk.py hello || stop "One of the agents did not answer"
echo
echo "READY. Two agents with the same code. desk-plain has no badge, and desk-badge has one"
