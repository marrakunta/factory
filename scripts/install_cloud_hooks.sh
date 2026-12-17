#!/usr/bin/env bash
# Install the factory guard and formatter hooks at user level (~/.claude/settings.json).
#
# Why: project threads start in the folder that holds all repo checkouts, and Claude Code reads
# .claude/settings.json only from its working folder, never from sibling repos (CLAUDE.md is the
# exception). So a product's own .claude/ hooks work on the owner's Mac and in Remote Control, but not
# in cloud threads. The cloud environment's setup script runs this once per fresh container:
#   if [ -f factory/scripts/install_cloud_hooks.sh ]; then bash factory/scripts/install_cloud_hooks.sh; fi
#
# Idempotent: replaces only the hook entries it owns (marked by "factory-hooks"), keeps the rest.
#   scripts/install_cloud_hooks.sh [settings-file]   (default ~/.claude/settings.json)
set -euo pipefail
hooks="$(cd "$(dirname "$0")/.." && pwd)/templates/.claude/hooks"
target="${1:-$HOME/.claude/settings.json}"
mkdir -p "$(dirname "$target")"
python3 - "$hooks" "$target" <<'PY'
import json, sys
from pathlib import Path
hooks, target = sys.argv[1], Path(sys.argv[2])
template = json.loads((Path(hooks).parent / "settings.json").read_text())
settings = json.loads(target.read_text()) if target.exists() and target.read_text().strip() else {}
all_hooks = settings.setdefault("hooks", {})
for event, groups in template["hooks"].items():
    kept = [g for g in all_hooks.get(event, []) if not any("factory-hooks" in h.get("command", "") for h in g.get("hooks", []))]
    for g in groups:
        g = json.loads(json.dumps(g))
        for h in g["hooks"]:
            script = h["command"].split("/.claude/hooks/")[1].rstrip('"')
            h["command"] = f'python3 "{hooks}/{script}" # factory-hooks'
        kept.append(g)
    all_hooks[event] = kept
target.write_text(json.dumps(settings, indent=2) + "\n")
print(f"factory hooks installed in {target} (from {hooks})")
PY
