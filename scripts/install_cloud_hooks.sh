#!/usr/bin/env bash
# Install the factory guard and formatter hooks at user level (~/.claude/settings.json).
#
# Why: project threads start in the folder that holds all repo checkouts, and Claude Code reads
# .claude/settings.json only from its working folder, never from sibling repos (CLAUDE.md is the
# exception). So a product's own .claude/ hooks work on the owner's Mac and in Remote Control, but not
# in cloud threads. The cloud environment's setup script runs this once per fresh container:
#   if [ -f factory/scripts/install_cloud_hooks.sh ]; then bash factory/scripts/install_cloud_hooks.sh
#   else echo "WARNING: factory not cloned, cloud hooks NOT installed"; fi
#
# The hook scripts are copied next to the settings file (factory-hooks/), so a thread that checks out
# an old factory commit does not remove its own guard. A missing script means allow, never block.
# Idempotent: replaces only the hook entries it owns (marked by "factory-hooks"), keeps the rest.
#   scripts/install_cloud_hooks.sh [settings-file]   (default ~/.claude/settings.json)
set -euo pipefail
src="$(cd "$(dirname "$0")/.." && pwd)/templates/.claude"
target="${1:-$HOME/.claude/settings.json}"
hooks="$(dirname "$target")/factory-hooks"
mkdir -p "$hooks"
cp "$src/hooks/"*.py "$hooks/"
mkdir -p "$hooks/git"
cp "$src/hooks/git/pre-push" "$src/hooks/git/pre-commit" "$hooks/git/"
chmod +x "$hooks/git/pre-push" "$hooks/git/pre-commit"
# Cloud threads preload Claude Code before this script runs, so the Claude hooks below only take
# effect where the session starts later. git reads its global config on every command, so the
# pre-push rules (no push to main, no force-push outside claude/*) and the pre-commit rules (no .env
# file, no key, noreply email in a public repo; ADR 0019 D5) hold in every thread at once.
if [ -z "${1:-}" ]; then git config --global core.hooksPath "$hooks/git"; fi
python3 - "$hooks" "$target" "$src/settings.json" <<'PY'
import json, sys
from pathlib import Path
hooks, target = sys.argv[1], Path(sys.argv[2])
template = json.loads(Path(sys.argv[3]).read_text())
settings = json.loads(target.read_text()) if target.exists() and target.read_text().strip() else {}
all_hooks = settings.setdefault("hooks", {})
for event, groups in template["hooks"].items():
    kept = [g for g in all_hooks.get(event, []) if not any("factory-hooks" in h.get("command", "") for h in g.get("hooks", []))]
    for g in groups:
        g = json.loads(json.dumps(g))
        for h in g["hooks"]:
            script = h["command"].split("/.claude/hooks/")[1].split('"')[0]
            h["command"] = f'f="{hooks}/{script}"; [ -f "$f" ] || exit 0; python3 "$f" # factory-hooks'
        kept.append(g)
    all_hooks[event] = kept
target.write_text(json.dumps(settings, indent=2) + "\n")
print(f"factory hooks installed in {target} (from {hooks})")
PY
