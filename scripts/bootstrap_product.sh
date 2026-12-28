#!/usr/bin/env bash
# Lay out a new product folder from the factory templates. Does not touch git or GitHub.
#   scripts/bootstrap_product.sh <path> <name> ["one line description"]
set -euo pipefail
dest="${1:?usage: bootstrap_product.sh <path> <name> [description]}"
name="${2:?product name required}"
desc="${3:-One-line description of $name.}"
here="$(cd "$(dirname "$0")/.." && pwd)"
t="$here/templates"
if [[ -e "$dest/CLAUDE.md" ]]; then echo "refusing: $dest already has CLAUDE.md" >&2; exit 1; fi
mkdir -p "$dest/docs/adr" "$dest/specs" "$dest/.github/ISSUE_TEMPLATE"
cp "$t/adr-template.md"  "$dest/docs/adr/0000-template.md"
cp "$t/spec-template.md" "$dest/specs/0000-template.md"
cp "$t/primitives.yaml"  "$dest/docs/primitives.yaml"
cp "$t/github/pull_request_template.md" "$dest/.github/"
cp "$t/github/ISSUE_TEMPLATE/"*.md "$dest/.github/ISSUE_TEMPLATE/"
cp "$here/.gitignore" "$dest/.gitignore"
# Guardrails as hooks (docs/process/guardrails.md): block .env reads, rm -rf, force-push, push to main,
# Railway deletions; format each edited file with the product's formatter.
mkdir -p "$dest/.claude/hooks"
cp "$t/.claude/settings.json" "$dest/.claude/"
cp "$t/.claude/hooks/"*.py "$dest/.claude/hooks/"
# Independent QA (docs/process/qa.md): every product gets the same tooling and guard workflows.
# Left to fill by hand: {{START_COMMAND}}/{{HEALTH_PATH}} in qa/playwright.qa.config.ts, the globs in qa/mutation.json,
# and `include qa/qa.mk` in the product Makefile (the same QA targets everywhere, ADR 0021 D4).
mkdir -p "$dest/.github/workflows"
cp -R "$t/qa" "$dest/qa"
for f in qa.yml qa-guard.yml qa-mutation-full.yml; do sed -e 's/{{WORKDIR}}/./g' "$t/github/workflows/$f" > "$dest/.github/workflows/$f"; done
sed -e "s/{{NAME}}/$name/g" "$t/product-focus.md" > "$dest/docs/focus.md"
for f in CLAUDE.md PRODUCT.md REPORT.md; do
  sed -e "s/{{NAME}}/$name/g" -e "s/{{ONE_LINE_DESCRIPTION}}/$desc/g" "$t/$f" > "$dest/$f"
done
echo "created $name in $dest; add it to projects.yaml; fill the {{...}} marks in qa/ and add 'include qa/qa.mk' to the Makefile (docs/process/new-product.md step 5)"
