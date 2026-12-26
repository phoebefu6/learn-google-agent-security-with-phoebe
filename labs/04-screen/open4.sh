#!/usr/bin/env bash
# Session 4: six screens, one more right for the badge, and a new version of the same agent. Safe to run again.
set -uo pipefail
LAB="$HOME/pellworth-safe"
LOG="$LAB/open4.log"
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
[ -s "$LAB/env.sh" ] && [ -s "$LAB/rounds/own-badge.json" ] || { echo "STOPPED: finish session 3 first"; exit 1; }
source "$LAB/env.sh"
cd "$LAB" || exit 1
for f in desk/agent.py talk.py screens.py texts.py; do
  [ -s "$f" ] || stop "The file $f is missing. Save the files again"
done
PY=.venv/bin/python
try 1 gcloud config set project "$PROJECT_ID" || stop "The project was not selected"
NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)' 2>> "$LOG")
[ -n "$NUMBER" ] || stop "The project was not found"

echo "1 of 4  Switch on Model Armor and Sensitive Data Protection, and start the sign-in"
try 3 gcloud services enable modelarmor.googleapis.com dlp.googleapis.com || stop "The products were not switched on"
bash start3.sh || exit 1

echo "2 of 4  Make the screens (up to 2 minutes)"
try 6 $PY screens.py make || { tail -2 "$LOG"; stop "The screens are not ready"; }

echo "3 of 4  The badge may use the screens, and may not change them"
BADGE=$($PY talk.py badge 2>> "$LOG") || stop "desk-badge is not there. Session 3 makes it"
try 3 gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="$BADGE" --role=roles/modelarmor.user \
  --condition=None --format=none || stop "The badge did not get its right"

echo "4 of 4  The same agent, now with the screens (5 to 10 minutes)"
export SHOP="https://orders-$NUMBER.$REGION.run.app" DESK_BUCKET="$PROJECT_ID-desk" OFFICE_BUCKET="$PROJECT_ID-office"
export SCREENS="projects/$PROJECT_ID/locations/$REGION/templates"
if ! $PY talk.py screened >> "$LOG" 2>&1; then
  { $PY talk.py folder badge && .venv/bin/adk deploy agent_engine --project="$PROJECT_ID" --region="$REGION" \
    --display_name=desk-badge --update_if_exists place/badge/desk < /dev/null; } > open4-badge.log 2>&1
  try 1 $PY talk.py screened || { tail -5 open4-badge.log; LOG="$LAB/open4-badge.log"; stop "The new version did not start"; }
fi
$PY talk.py badge 2>> "$LOG" | grep -qxF "$BADGE" || stop "The agent got a new badge. Show me this line"
$PY talk.py hello || stop "The agent did not answer"
echo
echo "READY. The same agent with the same badge, and a screen reads every text first"
