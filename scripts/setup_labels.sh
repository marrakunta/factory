#!/usr/bin/env bash
# Create the labels a product repo needs. Safe to run more than once.
#   scripts/setup_labels.sh <owner>/<repo>
set -euo pipefail
repo="${1:?usage: scripts/setup_labels.sh <owner>/<repo>}"
gh label create lane        --repo "$repo" --color 1D76DB --description "One task of an approved spec" --force
gh label create friction    --repo "$repo" --color FBCA04 --description "Something that slowed agents down" --force
gh label create risk:low    --repo "$repo" --color 0E8A16 --description "Auto-merge when green and reviewed" --force
gh label create risk:medium --repo "$repo" --color D4C5F9 --description "Auto-merge when green and reviewed" --force
gh label create risk:high   --repo "$repo" --color B60205 --description "Waits for the owner: gate G3 in chat" --force
gh label create fable       --repo "$repo" --color 5319E7 --description "Lane taken over by a Fable thread after two failed rounds" --force
gh label create qa          --repo "$repo" --color 5319E7 --description "QA thread PR: only qa/ changes (docs/process/qa.md)" --force
gh label create qa-tooling  --repo "$repo" --color C5DEF5 --description "Change to the QA tools themselves; reviewed, exempt from qa-guard" --force
gh label create bug         --repo "$repo" --color D73A4A --description "Behaviour differs from the spec" --force
gh label create escaped     --repo "$repo" --color 000000 --description "Bug found by the owner at or after G4: escaped QA" --force
echo "labels ready in $repo"
