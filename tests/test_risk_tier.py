"""Tests for scripts/risk_tier.py. Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import risk_tier  # noqa: E402


class RiskTier(unittest.TestCase):
    def tier(self, files, lines=50):
        return risk_tier.tier_for(files, lines)[0]

    def test_high_paths(self):
        for f in [".github/workflows/ci.yml", ".claude/settings.json", "templates/.claude/hooks/guard.py", "CLAUDE.md",
                  "Dockerfile", "railway.json", "server/app/migrations/0001_initial.sql", "server/migrations/002.sql",
                  "prisma/schema.prisma", "server/src/session.ts", "scripts/hash-password.mjs", "src/billing/plan.ts",
                  ".env.example", "qa/tools/guard.py", "qa/mutation.json", "templates/qa/tools/trace.py",
                  "qa/playwright.qa.config.ts", "App/Phrases/Phrases.entitlements", "App/Widgets/Info.plist", "docker-compose.yml"]:
            self.assertEqual(self.tier(["README.md", f]), "high", f)

    def test_low_only(self):
        for files in [["README.md", "docs/adr/0009-x.md"], ["tests/test_hooks.py"], ["app/src/a.test.ts", "e2e/flow.spec.ts"],
                      ["e2e/login.spec.ts"], ["qa/acceptance/a.qa.ts"], ["qa/pending.txt", "qa/known-bugs.txt", "qa/README.md"], ["qa/remarks.md", "qa/review-items.md"], ["design/shot.png"], ["Core/Tests/CoreTests/AT.swift"]]:
            self.assertEqual(self.tier(files), "low", files)

    def test_medium(self):
        self.assertEqual(self.tier(["app/src/peek.ts"]), "medium")
        self.assertEqual(self.tier(["scripts/next_step.py", "tests/test_scripts.py"]), "medium")
        self.assertEqual(self.tier(["docs/a.md"], 401), "medium")
        self.assertEqual(self.tier([]), "medium")
        self.assertEqual(self.tier(["templates/CLAUDE.md"]), "low")  # a template, not the repo's own instructions

    def test_above(self):
        self.assertTrue(risk_tier.above("high", "medium"))
        self.assertTrue(risk_tier.above("low", None))
        self.assertFalse(risk_tier.above("medium", "medium"))
        self.assertFalse(risk_tier.above("low", "high"))


if __name__ == "__main__":
    unittest.main()
