#!/usr/bin/env python3
"""PostToolUse formatter: formats the file an agent just wrote with the product's own formatter,
so style never reaches CI and no agent spends turns on it.

  JS/TS/CSS/JSON/HTML/MD  prettier from the nearest node_modules, if a prettier config is in reach
  Python                  ruff format, if the nearest pyproject.toml has [tool.ruff] (or ruff.toml)
  Swift                   swift format, if a .swift-format file is in reach

Finds the product root by walking up from the file, so it works from a product's own
.claude/settings.json and from the user-level install (factory/scripts/install_cloud_hooks.sh).
Never blocks and never fails the edit: silent when the formatter or its config is missing.
Formats only; lint autofixes (removing an import you are about to use) stay with `make verify`.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PRETTIER_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".css", ".scss",
                ".json", ".html", ".md", ".yaml", ".yml", ".vue", ".svelte"}
PRETTIER_CONFIGS = (".prettierrc", ".prettierrc.json", ".prettierrc.yaml", ".prettierrc.yml", ".prettierrc.js",
                    ".prettierrc.cjs", ".prettierrc.mjs", "prettier.config.js", "prettier.config.cjs",
                    "prettier.config.mjs", ".prettierrc.toml")
TIMEOUT = 45


def ancestors(path: Path):
    """The file's folder and its parents, stopping after the git root."""
    d = path.parent
    while True:
        yield d
        if (d / ".git").exists() or d.parent == d:
            return
        d = d.parent


def run(cmd: list[str], cwd: Path) -> None:
    try:
        subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=TIMEOUT)
    except Exception:
        pass


def prettier_root(f: Path) -> Path | None:
    for d in ancestors(f):
        if any((d / c).exists() for c in PRETTIER_CONFIGS):
            return d
        pkg = d / "package.json"
        if pkg.exists():
            try:
                if "prettier" in json.loads(pkg.read_text()):
                    return d
            except Exception:
                pass
    return None


def format_prettier(f: Path) -> None:
    root = prettier_root(f)
    if not root:
        return
    for d in [root, *ancestors(root / "x")]:
        bin_ = d / "node_modules" / ".bin" / "prettier"
        if bin_.exists():
            # .prettierignore is honoured for explicit paths; --ignore-unknown skips odd extensions.
            run([str(bin_), "--write", "--ignore-unknown", "--log-level", "silent", str(f)], root)
            return


def format_ruff(f: Path) -> None:
    for d in ancestors(f):
        py = d / "pyproject.toml"
        configured = (d / "ruff.toml").exists() or (d / ".ruff.toml").exists() or (
            py.exists() and "[tool.ruff" in py.read_text(errors="ignore"))
        if configured:
            ruff = d / ".venv" / "bin" / "ruff"
            exe = str(ruff) if ruff.exists() else shutil.which("ruff")
            if exe:
                run([exe, "format", "--quiet", str(f)], d)
            return
        if py.exists():
            return  # a pyproject without ruff: this product does not use it


def format_swift(f: Path) -> None:
    for d in ancestors(f):
        if (d / ".swift-format").exists():
            if shutil.which("swift"):
                run(["swift", "format", "format", "-i", str(f)], d)
            return


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        inp = payload.get("tool_input") or {}
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        if not path:
            return 0
        f = Path(path)
        if not f.is_absolute():
            f = Path(payload.get("cwd") or os.getcwd()) / f
        if not f.is_file() or "node_modules" in f.parts:
            return 0
        ext = f.suffix.lower()
        if ext in PRETTIER_EXT:
            format_prettier(f)
        elif ext in (".py", ".pyi"):
            format_ruff(f)
        elif ext == ".swift":
            format_swift(f)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
