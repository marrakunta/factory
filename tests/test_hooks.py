"""Tests for the guard and formatter hooks in templates/.claude/hooks and their installers.
Run: python -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Tests make their own repos and must not pick up a global hooksPath (install_cloud_hooks.sh sets one).
os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "templates" / ".claude" / "hooks"


def run_hook(name, payload):
    p = subprocess.run([sys.executable, str(HOOKS / name)], input=json.dumps(payload),
                       capture_output=True, text=True, timeout=30)
    return p.returncode, p.stderr


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.repos = {}
        for slug, branch in [("marrakunta/unfold", "main"), ("marrakunta/ventures", "main"),
                             ("marrakunta/feature", "claude/x")]:
            repo = base / slug.split("/")[1]
            repo.mkdir()
            git(repo, "init", "-q", "-b", branch)
            git(repo, "remote", "add", "origin", f"https://github.com/{slug}.git")
            cls.repos[slug.split("/")[1]] = repo
        cls.base = base

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def bash(self, cmd, cwd=None):
        return run_hook("guard.py", {"tool_name": "Bash", "tool_input": {"command": cmd},
                                     "cwd": str(cwd or self.repos["feature"])})

    def assertBlocked(self, cmd, rule, cwd=None):
        code, err = self.bash(cmd, cwd)
        self.assertEqual(code, 2, f"not blocked: {cmd}")
        self.assertIn(f"({rule})", err)

    def assertAllowed(self, cmd, cwd=None):
        code, err = self.bash(cmd, cwd)
        self.assertEqual(code, 0, f"blocked: {cmd}\n{err}")

    def test_env_files(self):
        for cmd in ["cat .env", "cat app/.env.local", "source .env && npm start", "grep KEY ../unfold/.env",
                    "cp .env.production /tmp/x", "less ~/dev/x/.env", "echo x > .env", "wc -l < .env 2>&1", "echo $(cat .env)", "printf '%s' \"`cat .env`\"", "python -c 1 < .env", "echo A=1 >> .env", "cat > .env <<EOF\nA=1\nEOF"]:
            self.assertBlocked(cmd, "env")
        for cmd in ["cat .env.example", "cp .env.sample .env.example", "echo $NODE_ENV", "node -e process.env.X",
                    "python -c 'import os; os.environ'", "direnv allow .envrc", "grep -r import.meta.env src",
                    "git commit -m 'guard: block .env reads'", "cat > CLAUDE.md <<'EOF'\nNever read .env files\nEOF",
                    "gh api -X POST repos/o/r/issues/1/comments -f body='no .env* in logs'",
                    "grep -rn '\\.env' .gitignore", "echo '.env' >> .gitignore", "printf '.env\\n' >> .dockerignore"]:
            self.assertAllowed(cmd)
        for tool in ["Read", "Edit", "Write"]:
            code, _ = run_hook("guard.py", {"tool_name": tool, "tool_input": {"file_path": "/x/app/.env"}})
            self.assertEqual(code, 2)
            code, _ = run_hook("guard.py", {"tool_name": tool, "tool_input": {"file_path": "/x/.env.example"}})
            self.assertEqual(code, 0)
        code, _ = run_hook("guard.py", {"tool_name": "Grep", "tool_input": {"pattern": "K", "path": "server/.env"}})
        self.assertEqual(code, 2)

    def test_rm_rf(self):
        for cmd in ["rm -rf /", "rm -rf ~", "rm -rf .", "rm -fr src", "rm -r -f app", "rm --recursive --force x",
                    "sudo rm -rf /var", "cd app && rm -Rf *", "rm -rf node_modules/../src", "rm -rf", "rm -rf /tmp", "rm -rf reports",
                    "find . -name x -exec rm -rf {} +"]:
            self.assertBlocked(cmd, "rm")
        for cmd in ["rm -rf node_modules", "rm -rf app/dist test-results", "rm -rf /tmp/build-1", "rm -rf /tmp/x/*",
                    "rm -r src/old", "rm -f file.txt", "rm -rf ./coverage", "git rm -rf --cached x"]:
            self.assertAllowed(cmd)

    def test_force_push(self):
        for cmd in ["git push --force", "git push -f origin claude/x", "git push origin +claude/x",
                    "git push -uf origin claude/x", "git push --mirror", "git push --force-with-lease origin main",
                    "git push --force-with-lease origin feature/y"]:
            self.assertBlocked(cmd, "push")
        for cmd in ["git push -u origin claude/x", "git push --force-with-lease origin claude/x",
                    "git push --force-with-lease", "git push origin HEAD:claude/x", "git push",
                    "git push --force-with-lease origin claude/x 2>&1", "git push --force-with-lease origin claude/x 2>&1 | tail -3",
                    "git push --force-with-lease origin claude/x > /dev/null", "git push -u origin claude/x &> /tmp/log",
                    "cat > x.sh <<'EOF'\ngit push --force origin \"$B\"\nEOF"]:
            self.assertAllowed(cmd)  # current branch of the feature repo is claude/x

    def test_push_main(self):
        unfold = self.repos["unfold"]
        for cmd in ["git push origin main", "git push origin HEAD:main", "git push origin claude/x:refs/heads/main",
                    "git push", "git push -u origin HEAD", "git push origin :main", "git push --delete origin master",
                    "git push --all origin"]:
            self.assertBlocked(cmd, "push", cwd=unfold)
        self.assertBlocked("cd ../unfold && git push origin main", "push")
        self.assertBlocked(f"git -C {unfold} push", "push")
        self.assertAllowed("git push origin claude/x", cwd=unfold)
        self.assertBlocked("git checkout main && git push", "push")  # feature repo is on claude/x until the checkout
        self.assertBlocked("git switch main && git push origin HEAD", "push")
        # post-merge reset: -B names the branch, origin/main is only the start point
        self.assertAllowed("git checkout -B claude/x origin/main && git push --force-with-lease origin HEAD")
        self.assertAllowed("git checkout -B claude/x origin/main && git push --force-with-lease")
        self.assertBlocked("git checkout -b main origin/main && git push -u origin HEAD", "push")
        # the data-only ventures repo commits straight to main by its own CLAUDE.md
        self.assertAllowed("git push origin main", cwd=self.repos["ventures"])
        self.assertAllowed("cd ../ventures && git pull && git push", cwd=unfold)

    def test_gh_api_writes_to_main(self):
        self.assertBlocked("gh api -X PATCH repos/marrakunta/unfold/git/refs/heads/main -f sha=abc", "push")
        self.assertBlocked("gh api -X DELETE repos/marrakunta/unfold/git/refs/heads/main", "push")
        self.assertBlocked("gh api -X PUT repos/marrakunta/unfold/contents/a.md -f message=m -f content=x", "push")
        self.assertAllowed("gh api -X PUT repos/marrakunta/unfold/contents/a.md -f content=x -f branch=claude/x")
        self.assertAllowed("gh api repos/marrakunta/unfold/git/refs/heads/main")
        self.assertAllowed("gh api -X PUT repos/marrakunta/ventures/contents/a.md -f content=x")
        self.assertAllowed("gh api -X PUT repos/marrakunta/unfold/pulls/3/merge -f merge_method=squash")
        self.assertAllowed("gh api -X GET repos/o/r/contents/fleet.md -f ref=main")
        self.assertAllowed("gh api --method=GET repos/o/r/contents/fleet.md -f ref=main")
        self.assertBlocked("gh api -X POST repos/o/r/merges -f base=main -f head=claude/x", "push")

    def test_railway(self):
        for op in ["delete-service", "delete-volume", "delete-domain", "set-variables", "restore-database-to-time",
                   "reset-database-password", "railway-agent", "run-cloud-agent-task", "reset-bucket-credentials"]:
            code, err = run_hook("guard.py", {"tool_name": f"mcp__Railway__{op}", "tool_input": {"projectId": "p"}})
            self.assertEqual(code, 2, op)
            self.assertIn("(railway)", err)
        for op in ["list-services", "get-status", "list-variables", "redeploy", "list-deployments"]:
            code, _ = run_hook("guard.py", {"tool_name": f"mcp__Railway__{op}", "tool_input": {}})
            self.assertEqual(code, 0, op)
        for cmd in ["railway delete", "railway down", "railway variables --set A=1", "railway variables set A=1",
                    "railway volume delete v", "railway environment delete pr-3"]:
            self.assertBlocked(cmd, "railway")
        for cmd in ["railway logs", "railway status", "railway variables", "railway up --detach"]:
            self.assertAllowed(cmd)

    def test_broken_input_fails_open(self):
        p = subprocess.run([sys.executable, str(HOOKS / "guard.py")], input="not json", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("guard error", p.stderr)


class PrePushTest(unittest.TestCase):
    """The git pre-push hook, run by real git pushes into a local bare remote."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.hooks = HOOKS / "git"

    def tearDown(self):
        self.tmp.cleanup()

    def repo(self, slug):
        base = Path(self.tmp.name)
        url = str(base / "remotes" / f"{slug}.git")  # .../marrakunta/ventures.git: the hook reads owner/name from it
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", url], check=True)
        work = base / ("w_" + slug.replace("/", "_"))
        subprocess.run(["git", "clone", "-q", url, str(work)], check=True, capture_output=True)
        for args in (["config", "user.email", "t@t"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"],
                     ["remote", "set-url", "origin", url], ["checkout", "-q", "-b", "main"]):
            subprocess.run(["git", "-C", str(work), *args], check=True, capture_output=True)
        self.commit(work, "a")
        # seed main without the hook, as the history that already exists
        subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "main"], check=True, capture_output=True)
        return work

    def commit(self, work, name):
        (work / name).write_text(name)
        subprocess.run(["git", "-C", str(work), "add", name], check=True)
        subprocess.run(["git", "-C", str(work), "commit", "-q", "-m", name], check=True)

    def push(self, work, *args):
        return subprocess.run(["git", "-C", str(work), "-c", f"core.hooksPath={self.hooks}", "push", "-q", *args],
                              capture_output=True, text=True)

    def test_main_and_force(self):
        work = self.repo("marrakunta/unfold")
        self.commit(work, "b")
        p = self.push(work, "origin", "main")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nobody pushes main", p.stderr)
        self.assertEqual(self.push(work, "origin", "HEAD:claude/x").returncode, 0)
        self.assertEqual(self.push(work, "origin", "HEAD:feature/y").returncode, 0)
        subprocess.run(["git", "-C", str(work), "reset", "-q", "--hard", "HEAD~1"], check=True)
        self.commit(work, "c")
        self.assertEqual(self.push(work, "--force", "origin", "HEAD:claude/x").returncode, 0)  # claude/* may be rewritten
        p = self.push(work, "--force", "origin", "HEAD:feature/y")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("rewrites history", p.stderr)
        self.assertNotEqual(self.push(work, "origin", ":main").returncode, 0)  # deleting main

    def test_ventures_may_push_main(self):
        work = self.repo("marrakunta/ventures")
        self.commit(work, "b")
        self.assertEqual(self.push(work, "origin", "main").returncode, 0)


class PreCommitTest(unittest.TestCase):
    """The git pre-commit hook, run by real git commits."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.hooks = HOOKS / "git"

    def tearDown(self):
        self.tmp.cleanup()

    def repo(self, slug, email="1+t@users.noreply.github.com"):
        work = Path(self.tmp.name) / slug.replace("/", "_")
        subprocess.run(["git", "init", "-q", "-b", "claude/x", str(work)], check=True)
        for args in (["config", "user.email", email], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"],
                     ["remote", "add", "origin", f"https://github.com/{slug}.git"]):
            subprocess.run(["git", "-C", str(work), *args], check=True, capture_output=True)
        return work

    def commit(self, work, name, text="x\n"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text(text)
        subprocess.run(["git", "-C", str(work), "add", "-f", name], check=True)
        p = subprocess.run(["git", "-C", str(work), "-c", f"core.hooksPath={self.hooks}", "commit", "-q", "-m", name],
                           capture_output=True, text=True)
        if p.returncode:
            subprocess.run(["git", "-C", str(work), "rm", "-q", "--cached", name], check=True)
        return p

    def test_env_files_and_keys_are_refused(self):
        work = self.repo("marrakunta/unfold", email="me@example.com")  # private repo: any email
        self.assertEqual(self.commit(work, "app/a.ts").returncode, 0)
        self.assertEqual(self.commit(work, ".env.example", "KEY=\n").returncode, 0)
        for name in [".env", "server/.env.local", ".env.production"]:
            p = self.commit(work, name, "A=1\n")
            self.assertEqual(p.returncode, 1, name)
            self.assertIn("env:", p.stderr)
        # keys are built here so this file never holds one
        keys = ["sk-" + "ant-api03-" + "a1B2" * 8, "gh" + "p_" + "a1B2" * 9, "AK" + "IA" + "ABCDEFGH12345678",
                "-----BEGIN " + "OPENSSH PRIVATE KEY-----", "AI" + "za" + "a1B2_" * 7]
        for i, key in enumerate(keys):
            p = self.commit(work, f"src/k{i}.ts", f"const k = '{key}';\n")
            self.assertEqual(p.returncode, 1, key[:8])
            self.assertIn("secret:", p.stderr)
        # a file that is not UTF-8 in the same commit must not switch the scan off
        (work / "l.txt").write_bytes("caf\xe9\n".encode("latin-1"))
        subprocess.run(["git", "-C", str(work), "add", "l.txt"], check=True)
        p = self.commit(work, "src/k.txt", keys[0] + "\n")
        self.assertEqual(p.returncode, 1)
        self.assertIn("secret:", p.stderr)
        subprocess.run(["git", "-C", str(work), "rm", "-q", "--cached", "l.txt"], check=True)
        # an added line that starts with "++ " looks like a file header in the diff
        p = self.commit(work, "src/plus.txt", "a\n++ " + keys[1] + "\n")
        self.assertEqual(p.returncode, 1)
        ok = "const a = process.env.ANTHROPIC_API_KEY; // sk-ant-... goes in Railway\nconst sha = 'ghp_short';\n"
        self.assertEqual(self.commit(work, "src/ok.ts", ok).returncode, 0)

    def test_public_repo_takes_only_noreply_emails(self):
        work = self.repo("marrakunta/factory", email="me@example.com")
        p = self.commit(work, "a.md")
        self.assertEqual(p.returncode, 1)
        self.assertIn("not a noreply address", p.stderr)
        for email in ["1649468+someone@users.noreply.github.com", "noreply@anthropic.com"]:
            subprocess.run(["git", "-C", str(work), "config", "user.email", email], check=True)
            self.assertEqual(self.commit(work, f"{email}.md").returncode, 0, email)

    def test_broken_hook_input_fails_open(self):
        p = subprocess.run([sys.executable, str(self.hooks / "pre-commit")], cwd=self.tmp.name, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)  # not a git repository
        self.assertIn("commit allowed", p.stderr)


class FormatTest(unittest.TestCase):
    def test_runs_project_formatters_and_stays_silent_without_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            log = root / "calls.log"
            # fake prettier and ruff that record their arguments
            for path, body in [(root / "node_modules/.bin/prettier", "prettier"), (root / "server/.venv/bin/ruff", "ruff")]:
                path.parent.mkdir(parents=True)
                path.write_text(f'#!/bin/sh\necho "{body} $*" >> "{log}"\n')
                path.chmod(0o755)
            (root / ".prettierrc.json").write_text("{}")
            (root / "server").mkdir(exist_ok=True)
            (root / "server/pyproject.toml").write_text("[tool.ruff]\nline-length = 100\n")
            ts, py, txt = root / "src/a.ts", root / "server/b.py", root / "notes.txt"
            for f in (ts, py, txt):
                f.parent.mkdir(exist_ok=True)
                f.write_text("x")
            for f in (ts, py, txt, root / "missing.ts"):
                code, _ = run_hook("format.py", {"tool_name": "Write", "tool_input": {"file_path": str(f)}})
                self.assertEqual(code, 0)
            calls = log.read_text().splitlines()
            self.assertEqual(len(calls), 2, calls)
            self.assertTrue(calls[0].startswith("prettier --write") and calls[0].endswith("src/a.ts"))
            self.assertTrue(calls[1].startswith("ruff format") and calls[1].endswith("server/b.py"))

    def test_no_config_no_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / "a.py").write_text("x")
            (root / "pyproject.toml").write_text("[project]\nname='x'\n")
            code, _ = run_hook("format.py", {"tool_name": "Edit", "tool_input": {"file_path": str(root / "a.py")}})
            self.assertEqual(code, 0)


class InstallTest(unittest.TestCase):
    def test_settings_point_at_existing_hooks(self):
        for settings, base in [(ROOT / "templates/.claude/settings.json", ROOT / "templates"),
                               (ROOT / ".claude/settings.json", ROOT)]:
            data = json.loads(settings.read_text())
            deny = data["permissions"]["deny"]  # ADR 0019 D6: the file tools never open a secrets file
            for rule in ("Read(.env)", "Edit(.env)", "Read(.env.local)", "Edit(.env.production)"):
                self.assertIn(rule, deny)
            self.assertFalse([r for r in deny if "example" in r or r.endswith("(.env.*)")], "the examples stay readable")
            for groups in data["hooks"].values():
                for g in groups:
                    for h in g["hooks"]:
                        rel = h["command"].split("$CLAUDE_PROJECT_DIR/")[1].split('"')[0]
                        self.assertTrue((base / rel).exists(), f"{settings}: {rel}")

    def test_cloud_install_is_idempotent_and_keeps_other_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "settings.json"
            target.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "s"}]}]}}))
            for _ in range(2):
                subprocess.run(["bash", str(ROOT / "scripts/install_cloud_hooks.sh"), str(target)], check=True,
                               capture_output=True)
            data = json.loads(target.read_text())
            self.assertEqual(data["model"], "x")
            self.assertEqual(len(data["hooks"]["Stop"]), 1)
            self.assertEqual(len(data["hooks"]["PreToolUse"]), 1)
            cmd = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
            for hook in ("pre-push", "pre-commit"):
                self.assertTrue(os.access(Path(tmp) / "factory-hooks" / "git" / hook, os.X_OK), hook)
            installed = Path(tmp) / "factory-hooks" / "guard.py"
            self.assertIn(str(installed), cmd)  # a copy, so checking out an old factory commit keeps the guard
            bad = json.dumps({"tool_name": "Bash", "tool_input": {"command": "cat .env"}})
            p = subprocess.run(cmd, shell=True, input=bad, capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            # a missing hook script allows the call instead of blocking every tool
            installed.unlink()
            p = subprocess.run(cmd, shell=True, input=bad, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0)

    def test_template_commands_allow_when_script_missing(self):
        data = json.loads((ROOT / "templates/.claude/settings.json").read_text())
        cmd = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run(cmd, shell=True, input="{}", capture_output=True, text=True,
                               env={**os.environ, "CLAUDE_PROJECT_DIR": tmp})
            self.assertEqual(p.returncode, 0)

    def test_bootstrap_copies_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "p"
            subprocess.run(["bash", str(ROOT / "scripts/bootstrap_product.sh"), str(dest), "p"], check=True,
                           capture_output=True)
            for f in ["settings.json", "hooks/guard.py", "hooks/format.py"]:
                self.assertTrue((dest / ".claude" / f).exists(), f)
            focus = (dest / "docs/focus.md").read_text()
            self.assertTrue(focus.startswith("# p: focus"))
            self.assertNotIn("{{", focus)


if __name__ == "__main__":
    unittest.main()
