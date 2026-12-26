#!/usr/bin/env bash
# May this project have an Agent Gateway? Session 5 needs one. This tries it, writes down the answer, and cleans up.
# An idle gateway has no price on Google's list. It is deleted at the end anyway.
set -uo pipefail
LAB="$HOME/pellworth-safe"; LOG="$LAB/look-ahead.log"; ANSWER="$LAB/look-ahead.txt"
cd "$LAB" && source ./env.sh || exit 1
: > "$LOG"; : > "$ANSWER"
note() { echo "$1: $2" >> "$ANSWER"; echo "  $1: $2"; }
try() { local times=$1 i; shift; for i in $(seq "$times"); do "$@" >> "$LOG" 2>&1 && return 0; [ "$i" -lt "$times" ] && sleep 20; done; return 1; }
why() { grep -E "ERROR|message" "$LOG" | tail -2 | sort -u | sed "s/$PROJECT_ID/YOUR-PROJECT/g; s/$NUMBER/YOUR-NUMBER/g" | cut -c1-300; }
NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)' 2>> "$LOG")
[ -n "$NUMBER" ] || { echo "Could not read your project. Run this again."; exit 1; }

echo "Switching on five products (1 to 2 minutes)"
if ! try 3 gcloud services enable compute.googleapis.com networksecurity.googleapis.com \
  networkservices.googleapis.com iap.googleapis.com agentregistry.googleapis.com --project="$PROJECT_ID"; then
  note products no; why; exit 1
fi
note products yes

echo "Making a gateway (up to 5 minutes)"
cat > gateway.yaml <<EOF
name: look-ahead
protocols:
- MCP
googleManaged:
  governedAccessPath: AGENT_TO_ANYWHERE
registries:
- //agentregistry.googleapis.com/projects/$PROJECT_ID/locations/$REGION
EOF
if try 3 gcloud network-services agent-gateways import look-ahead --source=gateway.yaml \
  --location="$REGION" --project="$PROJECT_ID" --quiet; then
  note gateway yes
else
  note gateway no; why
fi

echo "Making an access rule, and attaching it to the project"
cat > rule.json <<EOF
[{"description": "A trial rule for an agent that does not exist", "effect": "ALLOW",
  "principals": ["principal://agents.global.proj-$NUMBER.system.id.goog/resources/aiplatform/projects/$NUMBER/locations/$REGION/reasoningEngines/1"],
  "operation": {"permissions": ["iap.googleapis.com/resources.egressViaIAP"]}}]
EOF
where=(--project="$PROJECT_ID" --location=global)
if try 2 gcloud iam access-policies create look-ahead --details-rules=rule.json "${where[@]}"; then
  note rule yes
  if try 2 gcloud iam policy-bindings create look-ahead "${where[@]}" \
    --policy="projects/$PROJECT_ID/locations/global/accessPolicies/look-ahead" \
    --target-resource="//cloudresourcemanager.googleapis.com/projects/$PROJECT_ID"; then
    note attached yes
  else
    note attached no; why
  fi
else
  note rule no; why
fi

echo "Cleaning up"
gcloud iam policy-bindings delete look-ahead "${where[@]}" --quiet >> "$LOG" 2>&1
grep -q "rule: yes" "$ANSWER" && try 3 gcloud iam access-policies delete look-ahead "${where[@]}" --quiet
gcloud network-services agent-gateways delete look-ahead --location="$REGION" --project="$PROJECT_ID" --quiet >> "$LOG" 2>&1
if left=$(gcloud network-services agent-gateways list --location="$REGION" --project="$PROJECT_ID" --format='value(name)' 2>> "$LOG") \
  && [ -z "$left" ]; then
  note cleaned yes
else
  note cleaned no; echo "  Run this script again in a few minutes"
fi
echo "Done. Whatever the answers are, session 5 has a way for both."
