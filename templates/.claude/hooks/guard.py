#!/usr/bin/env python3
"""PreToolUse guard: the factory's hard rules as a check the harness runs before every tool call.

Exit 2 blocks the call and shows the reason to the agent; exit 0 lets it through.
There is no approval file or bypass flag on purpose: the owner never runs commands, and an
agent could create any approval file. A blocked step goes to the owner as a yes/no card; they do it
in the provider's UI or approves a change to this file.

Blocked:
  env      reading or writing .env files (.env.example / .sample / .template are fine)
  rm       rm -rf outside /tmp and build output folders
  push     force-push (--force-with-lease is fine on claude/* branches), push or delete main/master,
           gh api writes to main (refs, contents) — except repos in DIRECT_PUSH_REPOS
  railway  Railway deletions, restores, password resets, and setting variables (MCP and CLI)

Wired by .claude/settings.json in each product (bootstrap_product.sh) and, for cloud project
threads whose working folder is above the repos, by factory/scripts/install_cloud_hooks.sh.
Tests: factory/tests/test_hooks.py.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

# Data-only repos whose own CLAUDE.md says to commit straight to main.
DIRECT_PUSH_REPOS = ("marrakunta/ventures",)
PROTECTED_BRANCHES = ("main", "master")
# Folders that rm -rf may remove anywhere: build output and caches that are rebuilt on demand.
DISPOSABLE = {
    "node_modules", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".turbo", ".vite",
    "coverage", ".nyc_output", "test-results", "playwright-report", "blob-report",
    ".stryker-tmp", "mutants", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache",
    ".venv", "venv", ".build", "DerivedData", ".gradle", "target", ".tmp", ".cache",
}
ENV_OK_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults")
ENV_RE = re.compile(r"(?<![\w.$\\-])((?:[\w./~${}-]*/)?\.env(?:\.[\w.-]+)?)(?![\w.-])")
RAILWAY_TOOL_RE = re.compile(r"^mcp__.*railway[^_]*__(?P<op>.+)$", re.I)
RAILWAY_BLOCKED_OPS = re.compile(
    r"^(delete-.*|set-variables|restore-.*|reset-database-password|revert-database-major-upgrade"
    r"|upgrade-database-major-version|disable-database-feature|uninstall-database-extension"
    r"|drop-database-index|reset-bucket-credentials"
    r"|railway-agent|run-cloud-agent-task|respond-cloud-agent-task)$"  # agents can delete or set variables themselves
)
FILE_TOOLS = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit"}
SEGMENT_SPLIT = re.compile(r"\|\||&&|[;|&\n]")
WRAPPERS = {"sudo", "command", "builtin", "exec", "nohup", "time", "env", "xargs", "nice"}


class Blocked(Exception):
    def __init__(self, rule: str, why: str):
        super().__init__(why)
        self.rule, self.why = rule, why


# ---------------------------------------------------------------- .env

def is_env_path(path: str) -> bool:
    base = os.path.basename(path.rstrip("/"))
    if not re.fullmatch(r"\.env(\.[\w.-]+)?", base):
        return False
    return not base.endswith(ENV_OK_SUFFIXES)


HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", re.S)
MESSAGE_RE = re.compile(r"""(?:\s-m|--message|--body|--title|\s-[fF]\s*(?:body|title|message)=)[= ]?\s*("(?:[^"\\]|\\.)*"|'[^']*')""")


def prose_free(cmd: str) -> str:
    """The command without heredoc bodies and commit/PR messages, which often mention .env in prose.
    The redirect that starts a heredoc (cat > .env <<EOF) stays and is still checked."""
    cmd = HEREDOC_RE.sub(lambda m: m.group(0).split("\n", 1)[0], cmd)
    return MESSAGE_RE.sub(" ", cmd)


FD_DUP_RE = re.compile(r"\d*>&\d+|\d*<&\d+|>&-")          # 2>&1, >&2: no file involved
REDIRECT_RE = re.compile(r"(?:\d*>>?|<(?!<)|&>>?)\s*([^\s;|&<>]+)")  # > f, 2>> f, < f, &> f
HEREDOC_START_RE = re.compile(r"<<-?\s*(['\"]?)\w+\1")
QUOTED_ARGS_ONLY = {"echo", "printf"}  # `echo '.env' >> .gitignore` writes the word, it reads no file


def normalize(cmd: str) -> str:
    """Heredoc bodies and messages out, fd duplications out, so `2>&1` is not split on `&`."""
    return FD_DUP_RE.sub(" ", prose_free(cmd))


def strip_redirects(part: str) -> tuple[str, list[str]]:
    """(the part without redirections and heredoc markers, the redirect targets)."""
    targets = REDIRECT_RE.findall(HEREDOC_START_RE.sub(" ", part))
    return REDIRECT_RE.sub(" ", HEREDOC_START_RE.sub(" ", part)), targets


def check_env_part(part: str) -> None:
    rest, targets = strip_redirects(part)
    for t in targets:
        if is_env_path(t.strip("'\"")):
            raise Blocked("env", f"redirects to or from the secrets file {t!r}; never read or edit .env files")
    head = rest.split()
    if head and os.path.basename(head[0]) in QUOTED_ARGS_ONLY and "$(" not in rest and "`" not in rest:
        return
    for m in ENV_RE.finditer(rest):
        if is_env_path(m.group(1)):
            raise Blocked("env", f"touches the secrets file {m.group(1)!r}; never read or edit .env files")


def check_env_text(text: str) -> None:
    for part in SEGMENT_SPLIT.split(normalize(text)):
        check_env_part(part)


# ---------------------------------------------------------------- shell parsing

def segments(cmd: str) -> list[list[str]]:
    """Split a shell command into simple commands, each as a token list (best effort)."""
    out = []
    for part in SEGMENT_SPLIT.split(normalize(cmd)):
        part = strip_redirects(part)[0].strip().lstrip("({").strip()
        if not part:
            continue
        try:
            toks = shlex.split(part, comments=True)
        except ValueError:
            toks = part.split()
        # drop leading VAR=value assignments and wrappers like sudo / env
        while toks and (re.fullmatch(r"\w+=.*", toks[0]) or toks[0] in WRAPPERS):
            wrapper = toks[0] in WRAPPERS
            toks = toks[1:]
            while wrapper and toks and toks[0].startswith("-") and toks[0] != "--":
                toks = toks[1:]  # flags of the wrapper (sudo -E, env -i, xargs -0)
        if toks:
            toks[0] = os.path.basename(toks[0])
            out.append(toks)
    return out


# ---------------------------------------------------------------- rm -rf

def short_flags(tok: str) -> str:
    return tok[1:] if tok.startswith("-") and not tok.startswith("--") else ""


def safe_rm_target(t: str) -> bool:
    if any(ch in t for ch in "*?[") and not t.startswith("/tmp/"):
        return False
    norm = os.path.normpath(t)
    if norm.startswith("/tmp/") and ".." not in norm.split("/"):
        return True
    return ".." not in norm.split("/") and os.path.basename(norm) in DISPOSABLE


def check_rm(toks: list[str]) -> None:
    flags, targets, end = set(), [], False
    for t in toks[1:]:
        if not end and t == "--":
            end = True
        elif not end and t.startswith("--"):
            flags.add({"--recursive": "r", "--force": "f"}.get(t, ""))
        elif not end and t.startswith("-") and len(t) > 1:
            flags.update(short_flags(t).lower())
        else:
            targets.append(t)
    if {"r", "f"} <= flags and not (targets and all(safe_rm_target(t) for t in targets)):
        raise Blocked("rm", f"rm -rf {' '.join(targets) or '(no target)'}: only /tmp/... and build output folders "
                            f"({', '.join(sorted(list(DISPOSABLE))[:6])}, ...) may be force-removed")


# ---------------------------------------------------------------- git push

def git_in(directory: str, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def repo_slug(directory: str) -> str:
    url = git_in(directory, "remote", "get-url", "origin")
    m = re.search(r"[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else ""


def branch_of(ref: str) -> str:
    return re.sub(r"^refs/heads/", "", ref)


def check_git_push(args: list[str], cwd: str, current: str | None = None) -> None:
    """args: everything after `git`, with -C handled by the caller."""
    i = args.index("push")
    rest = args[i + 1:]
    force = lease = delete = everything = False
    positional = []
    for t in rest:
        if t in ("--force", "--mirror"):
            force = True
        elif t.startswith("--force-with-lease") or t == "--force-if-includes":
            lease = True
        elif t in ("--delete",):
            delete = True
        elif t in ("--all", "--branches"):
            everything = True
        elif t.startswith("--"):
            continue
        elif t.startswith("-") and len(t) > 1:
            fl = short_flags(t)
            force |= "f" in fl
            delete |= "d" in fl
        else:
            positional.append(t)
    refspecs = positional[1:]
    targets = []
    for spec in refspecs:
        if spec.startswith("+"):
            force = True
            spec = spec[1:]
        dst = spec.split(":", 1)[1] if ":" in spec else spec
        if spec.startswith(":"):
            delete = True
        if dst in ("HEAD", "@") or spec in ("HEAD", "@"):
            dst = (current or git_in(cwd, "symbolic-ref", "--short", "-q", "HEAD")) if dst in ("HEAD", "@") else dst
        targets.append(branch_of(dst))
    if not refspecs:
        if everything:
            targets = list(PROTECTED_BRANCHES)
        else:
            current = current or git_in(cwd, "symbolic-ref", "--short", "-q", "HEAD")
            targets = [current] if current else []
    if force:
        raise Blocked("push", "force-push rewrites history; use --force-with-lease, and only on your claude/* branch")
    if lease and not (targets and all(t.startswith("claude/") for t in targets)):
        raise Blocked("push", f"--force-with-lease is allowed only on claude/* branches, not {targets or 'the current branch'}")
    hits = [t for t in targets if t in PROTECTED_BRANCHES]
    if hits and repo_slug(cwd) not in DIRECT_PUSH_REPOS:
        verb = "delete" if delete else "push to"
        raise Blocked("push", f"{verb} {hits[0]}: nobody pushes main; open a PR from your claude/* branch")


def check_git(toks: list[str], cwd: str, switched: dict[str, str] | None = None) -> None:
    args, directory = toks[1:], cwd
    while args and args[0].startswith("-"):
        if args[0] == "-C" and len(args) > 1:
            directory = os.path.join(directory, os.path.expanduser(args[1]))
            args = args[2:]
        elif args[0] in ("-c", "--git-dir", "--work-tree") and len(args) > 1:
            args = args[2:]
        else:
            args = args[1:]
    if args and args[0] == "push":
        check_git_push(args, directory, (switched or {}).get(directory))


def check_gh(toks: list[str]) -> None:
    if len(toks) < 2 or toks[1] != "api":
        return
    joined = " ".join(toks)
    method, explicit = "GET", False
    for j, t in enumerate(toks):
        if t in ("-X", "--method") and j + 1 < len(toks):
            method, explicit = toks[j + 1].upper(), True
        elif t.startswith("--method="):
            method, explicit = t.split("=", 1)[1].upper(), True
        elif t.startswith("-X") and len(t) > 2:
            method, explicit = t[2:].upper(), True
    has_fields = any(t in ("-f", "-F", "--field", "--raw-field", "--input") for t in toks)
    if method == "GET" and has_fields and not explicit:
        method = "POST"  # gh api turns fields into a POST unless a method is given
    if method == "GET":
        return
    if any(f"repos/{r}/" in joined for r in DIRECT_PUSH_REPOS):
        return
    if re.search(r"/merges\b", joined) and re.search(r"\bbase=(main|master)\b", joined):
        raise Blocked("push", "gh api merges into main writes a merge commit straight to main")
    if re.search(r"git/refs/heads/(main|master)\b", joined):
        raise Blocked("push", f"gh api {method} on the main branch ref")
    if re.search(r"/contents/", joined) and method in ("PUT", "DELETE", "POST"):
        branch = re.search(r"\bbranch=([\w./-]+)", joined)
        if not branch or branch.group(1) in PROTECTED_BRANCHES:
            raise Blocked("push", "gh api contents write without branch=claude/... commits straight to main")


# ---------------------------------------------------------------- railway CLI

def check_railway_cli(toks: list[str]) -> None:
    words = [t for t in toks[1:] if not t.startswith("-")]
    flags = [t for t in toks[1:] if t.startswith("-")]
    if any(w in ("delete", "down", "remove", "rm") for w in words):
        raise Blocked("railway", f"`{' '.join(toks)}` deletes Railway resources")
    if words and words[0] in ("variables", "variable", "vars"):
        if "set" in words or "delete" in words or any(f in ("--set", "-s") or f.startswith("--set=") for f in flags):
            raise Blocked("railway", "setting Railway variables changes the live stand")


# ---------------------------------------------------------------- entry

def check_bash(cmd: str, cwd: str) -> None:
    check_env_text(cmd)
    directory = cwd
    switched: dict[str, str] = {}  # branch a `git checkout X &&` earlier in this command moves to, per folder
    for toks in segments(cmd):
        name = toks[0]
        if name == "cd" and len(toks) > 1:
            directory = os.path.normpath(os.path.join(directory, os.path.expanduser(toks[1])))
        elif name == "rm":
            check_rm(toks)
        elif name == "find" and "rm" in toks:
            check_rm(toks[toks.index("rm"):])  # find ... -exec rm -rf {} +
        elif name == "git":
            if len(toks) > 2 and toks[1] in ("checkout", "switch") and "--" not in toks:
                rest = toks[2:]
                new = [rest[i + 1] for i, t in enumerate(rest[:-1]) if t in ("-b", "-B", "-c", "-C", "--orphan")]
                plain = [t for t in rest if not t.startswith("-")]
                if new or plain:
                    switched[directory] = new[0] if new else plain[0]
            check_git(toks, directory, switched)
        elif name == "gh":
            check_gh(toks)
        elif name == "railway":
            check_railway_cli(toks)


def check(payload: dict) -> None:
    tool = payload.get("tool_name") or ""
    inp = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()
    if tool == "Bash":
        check_bash(str(inp.get("command") or ""), cwd)
    elif tool in FILE_TOOLS:
        path = str(inp.get("file_path") or inp.get("notebook_path") or "")
        if is_env_path(path):
            raise Blocked("env", f"{tool} on the secrets file {path!r}; never read or edit .env files")
    elif tool == "Grep":
        for key in ("path", "glob"):
            if is_env_path(str(inp.get(key) or "")):
                raise Blocked("env", f"Grep in the secrets file {inp.get(key)!r}")
    else:
        m = RAILWAY_TOOL_RE.match(tool)
        if m and RAILWAY_BLOCKED_OPS.match(m.group("op")):
            raise Blocked("railway", f"Railway {m.group('op')} is irreversible or changes the live stand")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        check(payload)
    except Blocked as b:
        print(f"BLOCKED by factory guard ({b.rule}): {b.why}.\n"
              "This is a hard rule, not a permission prompt. If the step is really needed, stop and ask the owner "
              "on a yes/no card; do not look for another way around it.", file=sys.stderr)
        return 2
    except Exception as e:  # a broken guard must not brick every session: fail open, but say so
        print(f"factory guard error (call allowed): {e!r}", file=sys.stderr)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
