#!/usr/bin/env bash
# Builds the project for Pellworth's service desk: billing, a budget alert, Gemini and the agent library.
# Safe to run again: it skips whatever is already there. Nothing it creates costs money.
set -uo pipefail
LAB="$HOME/pellworth-safe"
LOG="$LAB/setup.log"
mkdir -p "$LAB" && cd "$LAB" || exit 1
# Forget any other project this terminal was using, then load this one.
unset PROJECT_ID BILLING_ACCOUNT
touch env.sh && source ./env.sh

say()  { echo; echo "== $1"; }
stop() { echo; echo "STOPPED: $1"; echo "Fix that, then run this script again. Details are in $LOG"; exit 1; }
# try TIMES COMMAND...: a new account or API can take a minute to exist everywhere, so ask again.
try() {
  local times=$1 i; shift
  for i in $(seq "$times"); do
    "$@" >> "$LOG" 2>&1 && return 0
    [ "$i" -lt "$times" ] && sleep 10
  done
  return 1
}

say "1 of 5  Who and what pays"
echo "Signed in as $(gcloud config get-value account 2>/dev/null)"
read -r -p "Is that your personal account? Type y or n: " yes
[ "$yes" = "y" ] || stop "Switch to a browser profile with your personal account"
if [ -z "${BILLING_ACCOUNT:-}" ]; then
  ids=(); names=()
  while IFS=$'\t' read -r id name; do
    [ -n "$id" ] && ids+=("${id#billingAccounts/}") && names+=("$name")
  done < <(gcloud billing accounts list --filter=open=true --format='value(name,displayName)' 2>> "$LOG")
  [ "${#ids[@]}" -gt 0 ] || stop "No open billing account found. Create one in the billing console"
  for i in "${!ids[@]}"; do echo "  $((i + 1))) ${names[$i]}"; done
  read -r -p "Which billing account is your personal one? Type its number: " n
  [[ "$n" =~ ^[1-9][0-9]*$ ]] && [ "$n" -le "${#ids[@]}" ] || stop "That number is not on the list"
  BILLING_ACCOUNT="${ids[$((n - 1))]}"
fi

say "2 of 5  Project and billing"
state=""
[ -n "${PROJECT_ID:-}" ] && state=$(gcloud projects describe "$PROJECT_ID" --format='value(lifecycleState)' 2>> "$LOG")
if [ -z "${PROJECT_ID:-}" ] || [ "$state" = "DELETE_REQUESTED" ]; then
  PROJECT_ID="pellworth-safe-$(openssl rand -hex 3)"; state=""
fi
cat > env.sh <<EOF
export PROJECT_ID=$PROJECT_ID
export REGION=us-central1
export BILLING_ACCOUNT=$BILLING_ACCOUNT
# ADK reads these three: use Google Cloud with your sign-in, in this project.
export GOOGLE_GENAI_USE_ENTERPRISE=TRUE
export GOOGLE_CLOUD_PROJECT=$PROJECT_ID
export GOOGLE_CLOUD_LOCATION=global
EOF
source ./env.sh
[ "$state" = "ACTIVE" ] || try 1 gcloud projects create "$PROJECT_ID" --name="Pellworth Safe" \
  || stop "The project was not created"
try 1 gcloud config set project "$PROJECT_ID" || stop "The project was not selected"
try 3 gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT" \
  || stop "Billing was not linked"

say "3 of 5  Switch on Gemini (1 to 2 minutes)"
try 3 gcloud services enable aiplatform.googleapis.com billingbudgets.googleapis.com \
  cloudresourcemanager.googleapis.com \
  || stop "The products were not switched on"

say "4 of 5  Budget alert"
have_alert() {
  gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" --format='value(displayName)' 2>> "$LOG" \
    | grep -qx "$PROJECT_ID-alert"
}
# 10 is in your billing currency. Credits are left out, so they cannot hide the spending.
make_alert() {
  have_alert || gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" \
    --display-name="$PROJECT_ID-alert" --budget-amount=10 --calendar-period=month \
    --filter-projects="projects/$PROJECT_ID" --credit-types-treatment=exclude-all-credits \
    --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 \
    --threshold-rule=percent=1.0,basis=forecasted-spend
}
try 12 make_alert || stop "The budget alert was not created"

say "5 of 5  The agent library (2 to 4 minutes)"
ADK=2.17.1
have_adk() { .venv/bin/python -c "from importlib.metadata import version as v; import google.adk.runners; assert v('google-adk') == '$ADK'"; }
if ! have_adk >> "$LOG" 2>&1; then
  free=$(df -Pm "$HOME" | awk 'NR==2 {print $4}')
  if [ "$free" -lt 2000 ]; then
    echo "Only $free MB are free in your home folder, and the library needs up to 2000. Your biggest folders:"
    du -sm "$HOME"/* 2>/dev/null | sort -rn | head -5
    stop "Make some room first"
  fi
fi
get_adk() { have_adk || { python3 -m venv .venv && .venv/bin/pip install -q --no-cache-dir "google-adk==$ADK" && have_adk; }; }
try 3 get_adk || stop "The agent library was not installed. It needs Python 3.11 or newer"
echo "google-adk $ADK is ready"

echo
echo "READY. In this terminal, now run: source ~/pellworth-safe/env.sh"
