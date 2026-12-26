#!/usr/bin/env bash
# Session 6: a book of refunds, a limit in the orders service, and a sign-in for the person who says yes.
# The agent does not change at all. Safe to run again.
set -uo pipefail
LAB="$HOME/pellworth-safe"
LOG="$LAB/open6.log"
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
[ -s "$LAB/env.sh" ] && [ -s "$LAB/rounds/listed.json" ] || { echo "STOPPED: finish session 5 first"; exit 1; }
source "$LAB/env.sh"
cd "$LAB" || exit 1
for f in cloud/orders.py cloud/orders.json cloud/keys.json shop/signin.py oauth.py refunds.py; do
  [ -s "$f" ] || stop "The file $f is missing. Save the files again"
done
PY=.venv/bin/python
SHOP="https://orders-$NUMBER.$REGION.run.app"
try 1 gcloud config set project "$PROJECT_ID" || stop "The project was not selected"

echo "1 of 3  The sign-in service, now with an office for Ines"
bash start3.sh || exit 1

echo "2 of 3  A bucket for the book of refunds, and only the orders service may write in it"
BOOK="$PROJECT_ID-refunds"
account="orders-service@$PROJECT_ID.iam.gserviceaccount.com"
bucket() {
  gcloud storage buckets describe "gs://$BOOK" --format=none || gcloud storage buckets create "gs://$BOOK" \
    --project="$PROJECT_ID" --location="$REGION" --uniform-bucket-level-access --public-access-prevention
}
try 6 bucket || stop "The bucket was not created"
try 6 gcloud storage buckets add-iam-policy-binding "gs://$BOOK" --member="serviceAccount:$account" \
  --role=roles/storage.objectUser --format=none || stop "The orders service did not get its right"

echo "3 of 3  The orders service with a limit (3 to 6 minutes)"
limited() { curl -sf "$SHOP/hello" | grep -q '"alone"'; }
orders() {
  gcloud run deploy orders --source cloud --project="$PROJECT_ID" --region="$REGION" --quiet --service-account="$account" \
    --allow-unauthenticated --max-instances=1 --set-env-vars=BOOK=/book \
    --add-volume="name=book,type=cloud-storage,bucket=$BOOK" --add-volume-mount="volume=book,mount-path=/book" "$@"
}
# After a failed try, the service may already know the bucket. Then take it off first.
either() { orders || orders --clear-volume-mounts --clear-volumes; }
# A new right can need a few minutes. Without it, the service cannot open its book, and does not start.
limited || try 3 either || { tail -4 "$LOG" | sed "s/$PROJECT_ID/YOUR-PROJECT/g; s/$NUMBER/YOUR-NUMBER/g"; stop "The orders service was not deployed"; }
try 6 limited || stop "The orders service has no limit yet"
$PY refunds.py book > /dev/null 2>> "$LOG" || stop "Ines cannot open the book"
$PY talk.py hello || stop "The agent did not answer"
echo
echo "READY. Up to 25 dollars are booked at once. Every other refund waits for Ines"
