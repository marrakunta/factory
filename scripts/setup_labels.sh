#!/usr/bin/env bash
# Create the labels a product repo needs. Safe to run more than once.
#   scripts/setup_labels.sh <owner>/<repo>
set -euo pipefail
repo="${1:?usage: scripts/setup_labels.sh <owner>/<repo>}"
gh label create lane        --repo "$repo" --color 1D76DB --description "One task of an approved spec" --force
gh label create friction    --repo "$repo" --color FBCA04 --description "Something that slowed agents down" --force
gh label create risk:low    --repo "$repo" --color 0E8A16 --description "Auto-merge when green and reviewed" --force
gh label create risk:medium --repo "$repo" --color D4C5F9 --description "Auto-merge when green and reviewed" --force
gh label create risk:high   --repo "$repo" --color B60205 --description "Waits for Yuri: gate G3 in chat" --force
echo "labels ready in $repo"
